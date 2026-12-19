import sys,unittest,tempfile,hashlib,threading
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
from ipsw_backend import Firmware,apple_url,download_one,batch,firmwares
from device_model import profile
class FirmwareTests(unittest.TestCase):
 def item(self,data=b'firmware fixture',checksum=None):return Firmware('iPhone10,6','16.7','20H',len(data),False,'https://updates.cdn-apple.com/fixture.ipsw','sha256',checksum or hashlib.sha256(data).hexdigest())
 def opener(self,data):
  response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False);response.read.side_effect=[data,b''];response.geturl.return_value='https://updates.cdn-apple.com/fixture.ipsw';opener=Mock();opener.open.return_value=response;return opener
 def test_apple_url_policy(self):
  self.assertTrue(apple_url('http://appldnld.apple.com/fixture.ipsw',True).startswith('https:'))
  for value in ['https://evil.example/a.ipsw','http://appldnld.apple.com/a','https://user:pass@appldnld.apple.com/a','https://appldnld.apple.com:8080/a']:
   with self.assertRaises(ValueError):apple_url(value)
 def test_verified_download_and_existing_file_preservation(self):
  payload=b'firmware fixture';item=self.item(payload)
  with tempfile.TemporaryDirectory() as folder,patch('ipsw_backend.urllib.request.build_opener',return_value=self.opener(payload)):
   self.assertIn('verified',download_one(item,folder,threading.Event(),lambda *args:None));path=Path(folder)/item.filename;self.assertEqual(path.read_bytes(),payload)
   self.assertIn('Already',download_one(item,folder,threading.Event(),lambda *args:None));path.write_bytes(b'keep existing')
   with self.assertRaises(FileExistsError):download_one(item,folder,threading.Event(),lambda *args:None)
   self.assertEqual(path.read_bytes(),b'keep existing')
 def test_bad_checksum_never_publishes_final_or_leaves_partial(self):
  payload=b'firmware fixture';item=self.item(payload,'0'*64)
  with tempfile.TemporaryDirectory() as folder,patch('ipsw_backend.urllib.request.build_opener',return_value=self.opener(payload)):
   with self.assertRaisesRegex(ValueError,'checksum'):download_one(item,folder,threading.Event(),lambda *args:None)
   self.assertEqual(list(Path(folder).iterdir()),[])
 def test_cancel_cleans_owned_temporary_file(self):
  payload=b'firmware fixture';item=self.item(payload);cancel=threading.Event();opener=self.opener(payload)
  def read(size):cancel.set();return payload
  opener.open.return_value.read.side_effect=read
  with tempfile.TemporaryDirectory() as folder,patch('ipsw_backend.urllib.request.build_opener',return_value=opener):
   with self.assertRaises(InterruptedError):download_one(item,folder,cancel,lambda *args:None)
   self.assertEqual(list(Path(folder).iterdir()),[])
 def test_queue_rejects_insufficient_space_and_duplicate_selection(self):
  item=self.item()
  with tempfile.TemporaryDirectory() as folder:
   with self.assertRaises(ValueError):batch([item,item],folder)
   with patch('ipsw_backend.shutil.disk_usage',return_value=Mock(free=0)):
    with self.assertRaisesRegex(ValueError,'space'):batch([item],folder)
 def test_catalog_omits_unknown_hosts_and_missing_hashes(self):
  valid={'version':'16.7','buildid':'20H','filesize':10,'signed':False,'url':'https://appldnld.apple.com/fixture.ipsw','sha256sum':'0'*64}
  bad=dict(valid,url='https://evil.example/a.ipsw')
  with patch('ipsw_backend.catalog_json',return_value={'name':'Fixture','firmwares':[valid,bad]}):result=firmwares('iPhone10,6')
  self.assertEqual(len(result['Records']),1);self.assertEqual(result['Skipped'],1);self.assertFalse(result['Records'][0].signed)
 def test_model_family_and_home_button_selection(self):
  self.assertEqual(profile('iPad13,1')['family'],'iPad');self.assertTrue(profile('iPad13,1')['modern']);self.assertTrue(profile('iPhone10,6')['modern']);self.assertFalse(profile('iPhone12,8')['modern']);self.assertEqual(profile('malicious input')['product'],'')

 def test_ai_can_open_firmware_queue_without_downloading(self):
  from assistant_backend import Plan,execute
  runner=Mock();result=execute(Plan(('ipsw_open',)),runner,approved=True)
  self.assertIn('ipsw_open',result);self.assertEqual(runner.mock_calls,[])
