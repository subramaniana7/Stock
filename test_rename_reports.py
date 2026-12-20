import datetime as dt,hashlib,json,pathlib,tempfile,unittest
from unittest.mock import patch
import rename_reports as m
from report_paths import daily_path,weekly_path,monthly_path,weekly_filename,monthly_filename

class RenameTests(unittest.TestCase):
 def test_requested_examples_and_boundaries(self):
  start=dt.date(2026,12,14);root=pathlib.Path('reports')
  self.assertEqual(daily_path(root,start).name,'Daily FO Dec14-18-26.xlsx')
  self.assertEqual(weekly_filename(start),'Weekly FO Dec14-18-26.xlsx')
  self.assertEqual(weekly_filename(start,'NIFTY500'),'Weekly NIFTY500 Dec14-18-26.xlsx')
  self.assertEqual(monthly_filename(start),'Monthly FO DEC 26.xlsx')
  self.assertEqual(monthly_filename(start,'NIFTY500'),'Monthly NIFTY500 Dec26.xlsx')
  self.assertEqual(weekly_filename(dt.date(2026,11,30)),'Weekly FO Nov30-Dec4-26.xlsx')
  self.assertEqual(weekly_filename(dt.date(2026,12,28)),'Weekly FO Dec28-26-Jan1-27.xlsx')
 def test_full_migration_preserves_hashes_updates_four_receipts_and_pending_only(self):
  with tempfile.TemporaryDirectory() as folder:
   root=pathlib.Path(folder);out=root/'outputs/2026-12';out.mkdir(parents=True)
   names=['NSE_FO_Daily_OHLC_2026-12-14_to_2026-12-18.xlsx','Weekly Dec 14-18 2026.xlsx','NSE500 Weekly Dec 14-18 2026.xlsx','Monthly Dec 2026.xlsx','NSE500 Monthly Dec 2026.xlsx','Weekly Dec 14-18 2026.json']
   for name in names:(out/name).write_bytes(name.encode())
   sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
   for state,(kind,universe) in m.STATES.items():
    key='2026-12-14' if kind=='weekly' else '2026-12';name=('NSE500 ' if universe=='NIFTY500' else '')+('Weekly Dec 14-18 2026.xlsx' if kind=='weekly' else 'Monthly Dec 2026.xlsx')
    (root/state).write_text(json.dumps({'completed':{key:{'file':'2026-12/'+name,'sha256':sha(out/name)}}}))
   box=root/'email_outbox';box.mkdir();sent={'id':'sent','status':'sent','filename':names[1],'relative_file':'2026-12/'+names[1]}
   (box/'sent.json').write_text(json.dumps(sent));pending={**sent,'id':'pending','status':'pending'};(box/'pending.json').write_text(json.dumps(pending))
   before={str(t):sha(s) for s,t in m.plan(root)};result=m.migrate(root)
   self.assertEqual(result['workbooks'],5);self.assertTrue(all(sha(pathlib.Path(p))==v for p,v in before.items()))
   for state in m.STATES:
    receipt=next(iter(json.loads((root/state).read_text())['completed'].values()))
    self.assertTrue((root/'outputs'/receipt['file']).exists());self.assertEqual(sha(root/'outputs'/receipt['file']),receipt['sha256'])
   self.assertEqual(json.loads((box/'sent.json').read_text()),sent)
   self.assertEqual(json.loads((box/'pending.json').read_text())['filename'],'Weekly FO Dec14-18-26.xlsx')
   self.assertEqual(m.migrate(root)['renamed'],0)
 def test_collision_and_failed_rename_leave_originals_intact(self):
  with tempfile.TemporaryDirectory() as folder:
   root=pathlib.Path(folder);out=root/'outputs/2026-12';out.mkdir(parents=True)
   a=out/'Weekly Dec 14-18 2026.xlsx';b=out/'NSE500 Weekly Dec 14-18 2026.xlsx';a.write_bytes(b'A');b.write_bytes(b'B')
   target=weekly_path(root,dt.date(2026,12,14));target.write_bytes(b'existing')
   with self.assertRaises(FileExistsError):m.migrate(root)
   self.assertEqual(a.read_bytes(),b'A');target.unlink()
   real=pathlib.Path.rename;count=[0]
   def rename(source,dest):
    count[0]+=1
    if count[0]==2:raise PermissionError('Workbook is open')
    return real(source,dest)
   with patch.object(pathlib.Path,'rename',rename):
    with self.assertRaises(PermissionError):m.migrate(root)
   self.assertEqual(a.read_bytes(),b'A');self.assertEqual(b.read_bytes(),b'B');self.assertFalse(target.exists())

if __name__=='__main__':unittest.main(verbosity=2)
