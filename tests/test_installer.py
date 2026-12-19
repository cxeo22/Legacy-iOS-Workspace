import os,sys,tempfile,json,importlib.util,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
import installer
spec=importlib.util.spec_from_file_location('desktop_setup',ROOT/'install-desktop.py');desktop=importlib.util.module_from_spec(spec);spec.loader.exec_module(desktop)
class InstallerTests(unittest.TestCase):
 def test_versions_compare_numerically_and_invalid_values_are_not_paths(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'release.json').write_text(json.dumps({'version':'v1.10.0'}));self.assertEqual(installer.version(root),(1,10,0));(root/'release.json').write_text(json.dumps({'version':'../../other'}));self.assertEqual(installer.version(root),(0,0,0))
 def test_runtime_copy_does_not_include_source_control_or_existing_user_data(self):
  with tempfile.TemporaryDirectory() as folder:
   source=Path(folder)/'source';target=Path(folder)/'target';(source/'app').mkdir(parents=True);(source/'app/main.py').write_text('fixture');(source/'.git').mkdir();(source/'.git/private').write_text('private');(source/'engine/saved').mkdir(parents=True);(source/'engine/saved/keep').write_text('personal')
   installer.copy_runtime(source,target);self.assertTrue((target/'app/main.py').is_file());self.assertFalse((target/'.git').exists());self.assertFalse((target/'engine/saved').exists())
 def test_ready_marker_must_match_requirements(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'requirements.txt').write_text('fixture');(root/'.venv/bin').mkdir(parents=True);(root/'.venv/bin/python').write_text('fixture');(root/'.venv/.workspace-ready').write_text(installer.requirements_id(root));self.assertTrue(installer.ready(root));(root/'requirements.txt').write_text('changed');self.assertFalse(installer.ready(root))
 def test_desktop_path_uses_xdg_configuration_without_executing_it(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);(home/'.config').mkdir();(home/'.config/user-dirs.dirs').write_text('XDG_DESKTOP_DIR="$HOME/My Desktop"\n');self.assertEqual(desktop.desktop_directory(home),home/'My Desktop')
 def test_launcher_quotes_metacharacters_and_keeps_current_path_stable(self):
  text=desktop.entry(Path('/tmp/Space $here/current'));self.assertIn('installer.py',text);self.assertIn(' --launch',text);self.assertIn('\\$',text);self.assertIn('Terminal=false',text)
  with self.assertRaises(ValueError):desktop.quoted('bad\npath')
 def test_pin_does_not_replace_an_unrelated_desktop_file(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);(home/'Desktop').mkdir();old=home/'Desktop/Legacy iOS Workspace.desktop';old.write_text('unrelated')
   with patch.dict(os.environ,{'XDG_DATA_HOME':str(home/'data')}),patch('subprocess.run'):
    paths=desktop.install(home/'runtime/current',True,home)
   self.assertEqual(old.read_text(),'unrelated');self.assertEqual(len(paths),2);self.assertIn('X-LegacyIOS-Managed=true',paths[1].read_text())
