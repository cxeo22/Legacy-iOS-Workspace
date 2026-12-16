import io,json,hashlib,tempfile,unittest,zipfile,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
import updater as u
class UpdateTests(unittest.TestCase):
 def test_paths(self):
  for name in ('../app/x','/app/x','app/../../x','app\\x','C:/x','engine/saved/x','.venv/x'):self.assertFalse(u.allowed(name),name)
  self.assertTrue(u.allowed('app/main.py'))
 def test_verified_stage_and_apply_preserves_data(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'app').mkdir();(root/'app/main.py').write_text('old');(root/'engine/saved').mkdir(parents=True);(root/'engine/saved/keep').write_text('keep')
   buf=io.BytesIO()
   with zipfile.ZipFile(buf,'w') as z:
    z.writestr('Legacy-iOS-Linux-UI/app/main.py','new');z.writestr('Legacy-iOS-Linux-UI/release.json',json.dumps({'repository':'a/b','version':'v2'}));z.writestr('Legacy-iOS-Linux-UI/engine/saved/keep','bad')
   data=buf.getvalue();sums=(hashlib.sha256(data).hexdigest()+'  '+u.ASSET).encode();base='https://github.com/a/b/releases/download/v2/'
   release={'repository':'a/b','version':'v2','assets':[{'name':n,'browser_download_url':base+n} for n in (u.ASSET,'SHA256SUMS.txt')]}
   with patch.object(u,'ROOT',root),patch.object(u,'fetch',side_effect=lambda url,limit:sums if url.endswith('.txt') else data):
    u.stage(release);self.assertEqual((root/'app/main.py').read_text(),'old');u.apply_pending();self.assertEqual((root/'app/main.py').read_text(),'new');self.assertEqual((root/'engine/saved/keep').read_text(),'keep');self.assertTrue(list((root/'.updates').glob('backup-*')))
 def test_checksum_failure_does_not_stage(self):
  with tempfile.TemporaryDirectory() as d,patch.object(u,'ROOT',Path(d)),patch.object(u,'fetch',side_effect=[('0'*64+'  '+u.ASSET).encode(),b'bad']):
   base='https://github.com/a/b/releases/download/v2/'
   with self.assertRaisesRegex(ValueError,'checksum'):u.stage({'repository':'a/b','version':'v2','assets':[{'name':n,'browser_download_url':base+n} for n in (u.ASSET,'SHA256SUMS.txt')]})
   self.assertFalse((Path(d)/'.updates/pending').exists())
if __name__=='__main__':unittest.main()
