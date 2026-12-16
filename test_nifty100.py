import datetime as dt,hashlib,json,pathlib,tempfile,unittest
from unittest.mock import patch
import nifty100_membership as n

def fixture():
    return ('Symbol,Company Name,Industry,ISIN Code\n'+''.join(f'STOCK{i},Company {i},Industry,INE000000001\n' for i in range(100))).encode()

class Nifty100Tests(unittest.TestCase):
 def test_valid_list_and_duplicate_rejection(self):
    self.assertEqual(len(n.parse_members(fixture())),100)
    with self.assertRaises(ValueError):n.parse_members(fixture().replace(b'STOCK99,',b'STOCK98,'))
    with self.assertRaises(ValueError):n.parse_members(b'<html>Access denied</html>')
 def test_cache_integrity_and_no_silent_stale_list(self):
    with tempfile.TemporaryDirectory() as temp:
     root=pathlib.Path(temp);folder=root/'daily_data/nifty100';data=fixture()
     n.atomic(folder/'snapshot.csv',data)
     n.atomic(folder/'current.json',json.dumps({'downloaded_at':'2026-12-15T10:00:00+05:30','sha256':hashlib.sha256(data).hexdigest(),'snapshot_file':'snapshot.csv','source':n.URLS[0],'count':100}).encode())
     now=dt.datetime(2026,12,16,11,tzinfo=n.IST)
     self.assertEqual(len(n.load_members(root,now,True)['members']),100)
     with patch.object(n.urllib.request,'urlopen',side_effect=OSError('Offline')):
      with self.assertRaises(RuntimeError):n.load_members(root,now)
     (folder/'snapshot.csv').write_bytes(b'altered')
     with self.assertRaises(ValueError):n.load_members(root,now,True)

if __name__=='__main__':unittest.main(verbosity=2)
