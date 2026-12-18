"""Graphical preparation with the official tool's interactive TUI kept separate."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMainWindow,QVBoxLayout,QWidget,QCheckBox,QHBoxLayout,QMessageBox
from main import page,card,label,button,ROOT
from terminal import Terminal
from checkra1n_backend import compatibility,download,prepare,SOURCE,environment,usb_modes,postflight
class Session(QMainWindow):
 def __init__(self):
  super().__init__();self.setWindowTitle('checkra1n · Official interactive session');self.resize(1000,730);root=QWidget();v=QVBoxLayout(root);self.setCentralWidget(root);v.addWidget(label('Follow checkra1n’s own prompts. This window does not automatically start a jailbreak.','Subtitle'));self.terminal=Terminal();self.terminal.setPlainText('Official checkra1n session.');v.addWidget(self.terminal);self.live=label('Session starting…','CardTitle');v.insertWidget(1,self.live);self.result=label('Follow the official controls below.');v.insertWidget(2,self.result);self.timer=QTimer(self);self.timer.setInterval(1000);self.timer.timeout.connect(lambda:self.live.setText(str(usb_modes()['USB mode'])));self.timer.start();self.terminal.finished.connect(self.finished)
 def finished(self,code):
  self.timer.stop();self.result.setText('Official process exited with code '+str(code)+'. Reconnect normally and use Verify connection. Exit status is not proof of jailbreak success.')
 def closeEvent(self,event):
  if self.terminal.running():event.ignore();QMessageBox.warning(self,'Session active','Finish the official session before closing this window.');return
  self.timer.stop();super().closeEvent(event)
def build(owner):
 from manager import table,rows
 w,v=page();v.addWidget(label('Check compatibility. Download the official tool. Follow its interactive instructions.','Subtitle'))
 c,l=card();l.addWidget(label('checkra1n for Linux','CardTitle'));l.addWidget(label('Semi-tethered jailbreak integration · official 0.12.4 beta. Back up first. A reboot can require running checkra1n again. This does not remove Activation Lock or decrypt a locked iPhone.'));status=table(['Check','Result']);status.setMinimumHeight(200);rows(status,[('Status','Select a device and check compatibility.'),('Tool','Official checkra1n 0.12.4 beta'),('Launch','Interactive; requires confirmation')]);l.addWidget(status)
 def show(data):rows(status,list(data.items()));status.resizeRowsToContents()
 def verify_connection():owner.target_job('Post-checkra1n connection',lambda r,u:postflight(r,u),show)
 def check():owner.target_job('checkra1n compatibility',lambda r,u:compatibility(r.info(u)),show)
 workflow=QHBoxLayout();workflow.addWidget(button('1 · Host & USB check',lambda:owner.job('checkra1n host checks',lambda r:environment(),show)));workflow.addWidget(button('2 · Back up iPhone',owner.create_backup));workflow.addWidget(button('5 · Verify connection',verify_connection));l.addLayout(workflow)
 line=QHBoxLayout();line.addWidget(button('3 · Check this iPhone',check,True));line.addWidget(button('Download official tool',lambda:owner.job('Download checkra1n',lambda r:download(),show)));line.addWidget(button('Official instructions',lambda:__import__('PySide6.QtGui',fromlist=['QDesktopServices']).QDesktopServices.openUrl(__import__('PySide6.QtCore',fromlist=['QUrl']).QUrl(SOURCE))));l.addLayout(line);v.addWidget(c)
 c,l=card();l.addWidget(label('Before you start','CardTitle'));l.addWidget(label('1. Keep a verified backup.\n2. Connect only this iPhone directly by USB; unplug other normal/recovery/DFU devices.\n3. Unlock it and approve Trust.\n4. The official session handles recovery and DFU timing. Do not pre-enter recovery from another page.\n5. No untested-version, A11 BPR or passcode bypass flags are enabled.'));ack=QCheckBox('I have backed up and connected only the selected iPhone.');ack.setStyleSheet('QCheckBox::indicator{width:18px;height:18px;border:1px solid #888;border-radius:5px;background:#000} QCheckBox::indicator:checked{background:#fff;border-color:#fff}');l.addWidget(ack)
 def launch():
  if owner.media_session is not None:QMessageBox.information(owner,'Disconnect media','Disconnect Files & Photos before opening checkra1n.');return
  if not ack.isChecked():QMessageBox.information(owner,'Before launch','Complete the checklist and tick the confirmation first.');return
  if QMessageBox.warning(owner,'Open checkra1n','This opens the official privileged jailbreak tool for the selected device. The tool can modify iOS after its own Start/DFU prompts.\n\nDo you want to open the interactive session?',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
  def ready(command):
   try:
    owner.checkra1n_session=Session();owner.checkra1n_session.show();owner.checkra1n_session.terminal.start(command,ROOT)
   except Exception as exc:QMessageBox.warning(owner,'checkra1n could not open',str(exc))
  owner.target_job('Prepare checkra1n session',lambda r,u:prepare(r,u),ready)
 start=button('4 · Open interactive checkra1n',launch,True);start.setEnabled(False);ack.toggled.connect(start.setEnabled);l.addWidget(start);v.addWidget(c);v.addStretch();owner.checkra1n_status=status;return w
