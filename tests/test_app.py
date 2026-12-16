import os,sys,time,unittest,hashlib,subprocess
from pathlib import Path
from unittest.mock import patch,Mock
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'app'))
from model import WORKFLOWS,ENGINE,build_command,documented_options

class CommandTests(unittest.TestCase):
 def test_every_workflow_is_a_real_original_engine_command(self):
  allowed=documented_options()
  for wf in WORKFLOWS:
   c=build_command(wf);self.assertEqual(c[:2],['bash',str(ENGINE/'restore.sh')]);self.assertIn('--no-color',c)
   self.assertTrue(all(t.split('=',1)[0] in allowed for t in c[2:]))
 def test_arguments_are_values_not_shell_commands(self):
  c=build_command(WORKFLOWS[0],'--bootargs="a value; $(touch never)"',device='iPhone5,1',ecid='0x1234')
  self.assertIn('--bootargs=a value; $(touch never)',c);self.assertIn('--device=iPhone5,1',c)
 def test_invalid_options_and_identifiers(self):
  for kwargs in ({'extra':'--not-a-real-flag'},{'extra':'--debug ; rm -rf /'},{'device':'../etc'},{'ecid':'18446744073709551616'}):
   with self.assertRaises(ValueError):build_command(WORKFLOWS[0],**kwargs)
 def test_upstream_integrity(self):
  import json
  expected=json.loads((ROOT/'engine-sha256.json').read_text())
  for path,digest in expected.items():self.assertEqual(hashlib.sha256((ENGINE/path).read_bytes()).hexdigest(),digest)
 def test_scripts_have_linux_line_endings(self):
  for p in ROOT.glob('*.sh'):
   data=p.read_bytes();self.assertTrue(data.startswith(b'#!/usr/bin/env bash\n'));self.assertNotIn(b'\r',data)

class GuiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from PySide6.QtWidgets import QApplication
  from PySide6.QtGui import QFontDatabase
  from main import STYLE
  cls.app=QApplication.instance() or QApplication([])
  for p in (ROOT/'assets/fonts').glob('*.ttf'):QFontDatabase.addApplicationFont(str(p))
  cls.app.setStyleSheet(STYLE)
 def test_all_pages_and_workflow_details(self):
  from main import Window
  w=Window()
  try:
   self.assertEqual(w.stack.count(),6)
   for i in range(6):w.navigate(i);self.assertEqual(w.stack.currentIndex(),i)
   for i,wf in enumerate(WORKFLOWS):w.choose_workflow(i);self.assertEqual(w.wf_title.text(),wf.name)
  finally:w.close()
 def test_terminal_cursor_erase_and_history(self):
  from terminal import Terminal
  t=Terminal();t.stream.feed('first\r\nsecond\r\x1b[2Kdone');t.render()
  self.assertIn('first',t.toPlainText());self.assertIn('done',t.toPlainText());self.assertNotIn('second',t.toPlainText());t.close()
 def test_windows_cannot_start_original_engine(self):
  from terminal import Terminal
  t=Terminal()
  with patch('terminal.sys.platform','win32'):
   with self.assertRaises(RuntimeError):t.start(['bash','restore.sh'],ROOT)
  t.close()
 @unittest.skipUnless(sys.platform=='linux','Real PTY requires Linux; no USB operations are used by this test.')
 def test_linux_real_pty_input_and_controlling_terminal(self):
  from terminal import Terminal
  t=Terminal();t.resize(900,500);t.show();finished=[];t.finished.connect(finished.append)
  try:
   t.start(['bash','-c','stty -a </dev/tty >/dev/null || exit 7; printf "READY\\r\\n"; IFS= read -r value; printf "ECHO:%s\\r\\n" "$value"'],ROOT)
   limit=time.monotonic()+8;sent=False
   while time.monotonic()<limit and not finished:
    self.app.processEvents();time.sleep(.01)
    if 'READY' in t.toPlainText() and not sent:t.write(b'hello\r');sent=True
   self.assertEqual(finished,[0]);self.assertIn('ECHO:hello',t.toPlainText())
  finally:
   if t.running():t.interrupt()
   t.close()

class PolishTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  GuiTests.setUpClass();cls.app=GuiTests.app
 def test_pure_black_surfaces_and_image(self):
  import re
  from main import STYLE,DeviceArt
  from PySide6.QtGui import QImage
  fills=re.findall(r'background:(#[0-9a-fA-F]{6})',STYLE)
  self.assertTrue(fills);self.assertTrue(set(fills)<={'#000000','#ffffff'})
  for color in re.findall(r'#[0-9a-fA-F]{6}',STYLE):self.assertEqual(color[1:3].lower(),color[3:5].lower());self.assertEqual(color[3:5].lower(),color[5:7].lower())
  image=QImage(str(ROOT/'assets/iphone-4.png'));self.assertFalse(image.isNull());self.assertTrue(image.hasAlphaChannel())
  art=DeviceArt();self.assertFalse(art.phone.isNull());art.close()
 def test_real_navigation_button(self):
  from main import Window
  from PySide6.QtWidgets import QPushButton
  w=Window()
  try:
   match=next(b for b in w.findChildren(QPushButton) if b.text()=='Choose a workflow');match.click();self.assertEqual(w.stack.currentIndex(),1)
   w.resize(1060,720);w.show();self.app.processEvents();self.assertGreaterEqual(w.width(),1060)
  finally:w.close()
 def test_terminal_input_keys(self):
  from terminal import Terminal
  from PySide6.QtGui import QKeyEvent
  from PySide6.QtCore import QEvent,Qt
  t=Terminal()
  try:
   with patch.object(t,'running',return_value=True),patch.object(t,'write') as write:
    for key,payload in ((Qt.Key_Up,b'\x1b[A'),(Qt.Key_Return,b'\r'),(Qt.Key_Backtab,b'\x1b[Z')):
     t.keyPressEvent(QKeyEvent(QEvent.KeyPress,key,Qt.NoModifier));write.assert_called_with(payload)
    t.keyPressEvent(QKeyEvent(QEvent.KeyPress,Qt.Key_C,Qt.ControlModifier));write.assert_called_with(b'\x03')
  finally:t.close()
 def test_partial_unicode_output(self):
  from terminal import Terminal
  t=Terminal();t.stream.feed(t.decoder.decode(b'\xe2'));t.stream.feed(t.decoder.decode(b'\x9c\x93 ready'));t.render();self.assertIn('ready',t.toPlainText());t.close()

if __name__=='__main__':unittest.main()
