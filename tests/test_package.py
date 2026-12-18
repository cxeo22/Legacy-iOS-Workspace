import tempfile,subprocess,sys,zipfile,unittest,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
class PackageTests(unittest.TestCase):
 def test_archive_names_do_not_depend_on_checkout_folder(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory)/'Different-GitHub-Repo';(root/'qa').mkdir(parents=True);shutil.copy2(ROOT/'qa/package.py',root/'qa/package.py');(root/'README.md').write_text('fixture')
   subprocess.run([sys.executable,str(root/'qa/package.py')],check=True,capture_output=True)
   archive=Path(directory)/'Legacy-iOS-Linux-UI.zip';self.assertTrue(archive.is_file());self.assertTrue((Path(directory)/'Legacy-iOS-Linux-UI.tar.gz').is_file())
   with zipfile.ZipFile(archive) as z:self.assertIn('Legacy-iOS-Linux-UI/README.md',z.namelist())
