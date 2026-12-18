import sys,unittest,tempfile,hashlib
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
import checkra1n_backend as c
from assistant_backend import Plan,execute
U='a'*40
class Checkra1nTests(unittest.TestCase):
 def test_compatibility_limits(self):
  self.assertTrue(c.compatibility({'ProductType':'iPhone9,1','ProductVersion':'14.5'})['Eligible'])
  for product,version in [('iPhone6,1','12.5.7'),('iPhone10,6','14.3'),('iPhone12,1','13.0'),('iPhone9,1','15.0'),('iPhone9,1','14.8'),('iPhone9,1','11.4')]:self.assertFalse(c.compatibility({'ProductType':product,'ProductVersion':version})['Eligible'])
 def test_no_guess_when_information_missing(self):self.assertFalse(c.compatibility({})['Eligible'])
 def test_prepare_requires_exact_device_and_verified_binary(self):
  r=Mock();r.discover.return_value=[U,'b'*40]
  with patch('checkra1n_backend.platform.system',return_value='Linux'),patch('checkra1n_backend.verified') as verified:
   with self.assertRaises(Exception):c.prepare(r,U)
   verified.assert_not_called()
 def test_prepare_has_interactive_flags_only(self):
  r=Mock();r.discover.return_value=[U];r.info.return_value={'ProductType':'iPhone9,1','ProductVersion':'14.5'}
  with patch('checkra1n_backend.platform.system',return_value='Linux'),patch('checkra1n_backend.verified',return_value=True),patch('checkra1n_backend.shutil.which',return_value='/usr/bin/sudo'),patch('checkra1n_backend.binary',return_value=Path('/fixture/checkra1n')):
   self.assertEqual(c.prepare(r,U),['/usr/bin/sudo',str(Path('/fixture/checkra1n')),'-t'])
 def test_failed_checksum_cannot_install(self):
  response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False);response.read.return_value=b'corrupt'
  opener=Mock();opener.open.return_value=response
  with tempfile.TemporaryDirectory() as folder,patch.object(c,'DIRECTORY',Path(folder)),patch('checkra1n_backend.platform.system',return_value='Linux'),patch('checkra1n_backend.architecture',return_value='x86_64'),patch('checkra1n_backend.urllib.request.build_opener',return_value=opener):
   with self.assertRaisesRegex(Exception,'checksum'):c.download()
   self.assertEqual(list(Path(folder).iterdir()),[])
 def test_ai_open_is_navigation_only(self):
  r=Mock();result=execute(Plan(('checkra1n_open',)),r,approved=True);self.assertIn('checkra1n_open',result);self.assertEqual(r.mock_calls,[])
 def test_ai_compatibility_uses_selected_target(self):
  r=Mock();r.info.return_value={'ProductType':'iPhone9,1','ProductVersion':'14.5'}
  result=execute(Plan(('checkra1n_check',),U),r,approved=True);r.info.assert_called_once_with(U);self.assertTrue(result['checkra1n_check']['Eligible'])
