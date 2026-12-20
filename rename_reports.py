"""Rename report files and receipts transactionally, without changing workbook bytes."""
import argparse,contextlib,datetime as dt,hashlib,json,pathlib,re,shutil,uuid
from report_paths import MONTHS,weekly_path,monthly_path,daily_path,month_folder,weekly_filename,monthly_filename

STATES={'schedule_state.json':('weekly','FO'),'monthly_state.json':('monthly','FO'),
        'nifty500_weekly_state.json':('weekly','NIFTY500'),'nifty500_monthly_state.json':('monthly','NIFTY500')}
LOCKS=['scheduled_update.lock','monthly_update.lock','nifty500_weekly.lock','nifty500_monthly.lock','daily_update.lock']

def destination(root,kind,universe,start):
    if kind=='daily':return daily_path(root,start)
    name=weekly_filename(start,universe) if kind=='weekly' else monthly_filename(start,universe)
    return month_folder(root/'outputs',start)/name

def old_target(root,source):
    stem,dot,suffix=source.name.partition('.')
    if not dot:return None
    daily=re.fullmatch(r'NSE_FO_Daily_OHLC_(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})',stem)
    if daily:
        start=dt.date.fromisoformat(daily[1])
        if start.weekday()!=0 or dt.date.fromisoformat(daily[2])!=start+dt.timedelta(days=4):raise ValueError('Invalid daily period: '+source.name)
        return destination(root,'daily','FO',start).with_suffix('.'+suffix)
    monthly=re.fullmatch(r'(NSE500 )?Monthly ([A-Za-z]{3}) (\d{4})',stem)
    if monthly:
        start=dt.date(int(monthly[3]),MONTHS.index(monthly[2])+1,1)
        return destination(root,'monthly','NIFTY500' if monthly[1] else 'FO',start).with_suffix('.'+suffix)
    weekly=re.match(r'(NSE500 )?Weekly ([A-Za-z]{3}) (\d{1,2})',stem)
    years=re.findall(r'\b\d{4}\b',stem)
    if weekly and years:
        start=dt.date(int(years[0]),MONTHS.index(weekly[2])+1,int(weekly[3]));end=start+dt.timedelta(days=4)
        a=MONTHS[start.month-1];b=MONTHS[end.month-1]
        label=f'{a} {start.day} {start.year}-{b} {end.day} {end.year}' if start.year!=end.year else (f'{a} {start.day}-{b} {end.day} {start.year}' if start.month!=end.month else f'{a} {start.day}-{end.day} {start.year}')
        if stem!=(weekly[1] or '')+'Weekly '+label:return None
        if start.weekday()!=0:raise ValueError('Weekly period must begin Monday')
        return destination(root,'weekly','NIFTY500' if weekly[1] else 'FO',start).with_suffix('.'+suffix)
    return None

def plan(root):
    root=root.resolve();output=root/'outputs';moves=[]
    for source in sorted(output.rglob('*')):
        if not source.is_file() or source.name.startswith('~$'):continue
        target=old_target(root,source)
        if target is None:continue
        source=source.resolve();target=target.resolve()
        if output not in source.parents or output not in target.parents:raise ValueError('Path is outside outputs')
        if source!=target:moves.append((source,target))
    if len({str(t).casefold() for _,t in moves})!=len(moves):raise ValueError('Duplicate rename destinations')
    for _,target in moves:
        if target.exists():raise FileExistsError('Destination already exists: '+str(target))
    return moves

def atomic(path,value):
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temp.write_text(json.dumps(value,indent=2),encoding='utf-8');temp.replace(path)

@contextlib.contextmanager
def report_locks(root):
    import msvcrt
    held=[]
    try:
        for name in LOCKS:
            handle=(root/name).open('a+b')
            if handle.seek(0,2)==0:handle.write(b'0');handle.flush()
            handle.seek(0)
            try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            except OSError:handle.close();raise RuntimeError('A report task is running; retry after it finishes')
            held.append(handle)
        yield
    finally:
        for handle in reversed(held):handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1);handle.close()

def migrate(root,install_from=None):
    root=root.resolve()
    with report_locks(root):
        moves=plan(root)
        if not moves:return {'renamed':0,'message':'Names already updated'}
        backup=root/'backups'/('before_report_names_'+dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f'));backup.mkdir(parents=True)
        manifest=[{'from':str(s),'to':str(t),'sha256':hashlib.sha256(s.read_bytes()).hexdigest()} for s,t in moves]
        atomic(backup/'moves.json',manifest)
        originals={};updates={};installed=[];done=[]
        def remember(path):
            if path not in originals:
                originals[path]=path.read_bytes() if path.exists() else None
                if path.exists():
                    target=backup/path.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
        for name,(kind,universe) in STATES.items():
            path=root/name
            if not path.exists():continue
            state=json.loads(path.read_text())
            for key,receipt in state.get('completed',{}).items():
                start=dt.date.fromisoformat(key if kind=='weekly' else key+'-01')
                target=destination(root,kind,universe,start)
                # A stale or absent output must still be regenerated by the runner.
                if any(t==target for _,t in moves) or target.exists():receipt['file']=target.relative_to(root/'outputs').as_posix()
            remember(path);updates[path]=state
        mapping={s.relative_to(root/'outputs').as_posix():t for s,t in moves}
        for path in (root/'email_outbox').glob('*.json'):
            event=json.loads(path.read_text())
            if event.get('status')=='sent':continue
            target=mapping.get(event.get('relative_file',''))
            if target is None:
                matches=[t for s,t in moves if s.name==event.get('filename')]
                if len(matches)==1:target=matches[0]
            if target is not None:
                remember(path);event.update(filename=target.name,relative_file=target.relative_to(root/'outputs').as_posix());updates[path]=event
        if install_from:
            for name in ['report_paths.py','nifty500_update.py','rename_reports.py']:
                path=root/name;remember(path);installed.append((path,(install_from/name).read_bytes()))
        try:
            for source,target in moves:
                target.parent.mkdir(parents=True,exist_ok=True);source.rename(target);done.append((source,target))
            for item in manifest:
                if hashlib.sha256(pathlib.Path(item['to']).read_bytes()).hexdigest()!=item['sha256']:raise ValueError('File bytes changed during rename')
            for path,value in updates.items():atomic(path,value)
            for path,data in installed:
                temporary=path.with_suffix('.rename.tmp');temporary.write_bytes(data);temporary.replace(path)
            atomic(backup/'result.json',{'status':'complete','renamed':len(moves)})
        except Exception:
            for path,data in originals.items():
                if data is None:
                    if path.exists():path.unlink()
                else:path.write_bytes(data)
            for source,target in reversed(done):
                if target.exists() and not source.exists():target.rename(source)
            raise
        return {'renamed':len(moves),'workbooks':sum(t.suffix=='.xlsx' for _,t in moves),'backup':str(backup),'files':[str(t.relative_to(root/'outputs')) for _,t in moves if t.suffix=='.xlsx']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=pathlib.Path);p.add_argument('--apply',action='store_true');p.add_argument('--install-from',type=pathlib.Path);args=p.parse_args()
    print(json.dumps(migrate(args.folder,args.install_from) if args.apply else [{'from':str(s),'to':str(t)} for s,t in plan(args.folder)],indent=2))
