"""Validated current official Nifty 100 membership for report TradingView columns."""
import csv,datetime as dt,hashlib,io,json,pathlib,re,urllib.request,uuid

IST=dt.timezone(dt.timedelta(hours=5,minutes=30))
URLS=['https://www.niftyindices.com/IndexConstituent/ind_nifty100list.csv',
      'https://nsearchives.nseindia.com/content/indices/ind_nifty100list.csv']

def parse_members(data):
    rows=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
    required={'Symbol','Company Name','Industry','ISIN Code'}
    if not rows or not required.issubset(rows[0]):raise ValueError('Invalid Nifty 100 CSV schema')
    result=[];seen=set()
    for row in rows:
        member={key:row[key].strip() for key in required};symbol=member['Symbol']
        if not re.fullmatch(r'[A-Z0-9&_.-]+',symbol) or symbol in seen:raise ValueError('Invalid or duplicate Nifty 100 symbol')
        seen.add(symbol);result.append(member)
    if not 95<=len(result)<=110:raise ValueError('Unexpected Nifty 100 constituent count')
    return sorted(result,key=lambda row:row['Symbol'])

def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temp.write_bytes(data);temp.replace(path)

def load_members(root,now=None,offline=False):
    now=(now or dt.datetime.now(IST)).astimezone(IST)
    folder=pathlib.Path(root)/'daily_data/nifty100';info_file=folder/'current.json'
    info=json.loads(info_file.read_text()) if info_file.exists() else None
    fresh=info and dt.datetime.fromisoformat(info['downloaded_at']).astimezone(IST).date()==now.date()
    if not offline and not fresh:
        error=None
        for url in URLS:
            try:
                request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.niftyindices.com/'})
                with urllib.request.urlopen(request,timeout=30) as response:data=response.read()
                members=parse_members(data);sha=hashlib.sha256(data).hexdigest()
                filename=f'constituents_{now:%Y-%m-%d}_{sha[:12]}.csv'
                atomic(folder/filename,data)
                info={'source':url,'downloaded_at':now.isoformat(),'sha256':sha,'count':len(members),'snapshot_file':filename}
                atomic(info_file,json.dumps(info,indent=2).encode());break
            except Exception as ex:error=ex
        else:raise RuntimeError(f'Official Nifty 100 list unavailable: {error}')
    if not info:raise RuntimeError('No validated Nifty 100 list is cached')
    data=(folder/info['snapshot_file']).read_bytes()
    if hashlib.sha256(data).hexdigest()!=info['sha256']:raise ValueError('Nifty 100 list checksum mismatch')
    return {**info,'members':parse_members(data)}
