#!/usr/bin/env python3
"""A native Qt Linux interface for the unmodified Legacy iOS Kit engine."""
import os,sys,platform,shutil,json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from PySide6.QtCore import Qt,QUrl,QTimer,QRectF
from PySide6.QtGui import QFont,QFontDatabase,QIcon,QPixmap,QPainter,QPen,QColor,QDesktopServices
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QFrame,QLabel,QPushButton,QHBoxLayout,QVBoxLayout,QGridLayout,QListWidget,QStackedWidget,QScrollArea,QFileDialog,QMessageBox,QLineEdit,QFormLayout,QDialog,QDialogButtonBox)
from model import ROOT,ENGINE,WORKFLOWS,build_command,documented_options,readiness
from terminal import Terminal
from phone_web import register_scheme,make_view
register_scheme()

STYLE='''
*{font-family:"Ubuntu",sans-serif;font-size:14px;color:#eaeaea;}
QMainWindow,QWidget#Root{background:#000000;}
QWidget{background:transparent;}
QLabel#Brand{font-size:23px;font-weight:800;letter-spacing:1px;}
QLabel#Eyebrow{font-size:11px;color:#9d9d9d;letter-spacing:2px;}
QLabel#Title{font-size:34px;font-weight:750;letter-spacing:-1px;}
QLabel#HeroTitle{font-size:47px;font-weight:750;letter-spacing:-2px;}
QLabel#Subtitle{font-size:14px;color:#a6a6a6;}
QLabel#CardTitle{font-size:20px;font-weight:700;}
QLabel#Body{color:#aeaeae;line-height:1.6;}
QLabel#Pill{border:1px solid #383838;background:#000000;border-radius:13px;padding:6px 11px;font-size:11px;color:#c7c7c7;}
QFrame#Card{background:#000000;border:1px solid #2b2b2b;border-radius:23px;}
QFrame#Side{background:#000000;border:1px solid #242424;border-radius:25px;}
QPushButton{background:#000000;border:1px solid #383838;border-radius:19px;padding:11px 20px;font-weight:650;}
QPushButton:hover{background:#000000;border-color:#565656;}
QPushButton:pressed{background:#000000;}
QPushButton:focus{border:1px solid #ffffff;}
QLineEdit:focus{border-color:#ffffff;}
QPushButton:disabled{color:#6b6b6b;background:#000000;border-color:#2a2a2a;}
QPushButton#Primary{background:#ffffff;color:#121212;border-color:#ebebeb;}
QPushButton#Primary:hover{background:#ffffff;}
QPushButton#Primary:disabled{background:#000000;color:#8e8e8e;border-color:#383838;}
QPushButton#Nav{border:0;background:transparent;text-align:left;padding:13px 19px;color:#acacac;}
QPushButton#Nav:checked{background:#ffffff;color:#121212;}
QPushButton#Nav:hover:!checked{background:#000000;color:#f0f0f0;}
QListWidget{background:#000000;border:1px solid #2b2b2b;border-radius:19px;padding:9px;outline:none;}
QListWidget::item{padding:13px 10px;border-radius:13px;margin:2px;color:#b8b8b8;}
QListWidget::item:selected{background:#000000;color:#ffffff;border-left:2px solid #ffffff;font-weight:700;}
QLineEdit{background:#000000;border:1px solid #373737;border-radius:15px;padding:11px 14px;selection-background-color:#ffffff;selection-color:#000000;}
QPlainTextEdit#Terminal{background:#000000;border:1px solid #333333;border-radius:18px;padding:15px;font-family:"Ubuntu Mono",monospace;font-size:13px;color:#dbdbdb;selection-background-color:#4e4e4e;}
QScrollArea{border:0;background:transparent;}QScrollBar:vertical{background:transparent;width:8px;}QScrollBar::handle:vertical{background:#000000;border-radius:4px;min-height:35px;}QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
QStatusBar{background:#000000;color:#979797;border:0;}
QToolTip{background:#000000;color:#eee;border:1px solid #444;padding:8px;}
QDialog,QMessageBox{background:#000000;}

QComboBox,QDoubleSpinBox{background:#000000;border:1px solid #333333;border-radius:15px;padding:10px 14px;min-height:18px;}
QComboBox QAbstractItemView{background:#000000;color:#eeeeee;border:1px solid #444444;selection-background-color:#ffffff;selection-color:#000000;}
QTableWidget{background:#000000;alternate-background-color:#000000;border:1px solid #292929;border-radius:18px;padding:8px;gridline-color:#242424;selection-background-color:#ffffff;selection-color:#000000;}
QTableWidget::item{padding:9px 10px;border:0;}
QHeaderView::section{background:#000000;color:#aaaaaa;border:0;border-bottom:1px solid #333333;padding:12px 10px;font-weight:600;}
QTableCornerButton::section{background:#000000;border:0;}
QCheckBox::indicator,QTableView::indicator{width:17px;height:17px;border:1px solid #888888;border-radius:4px;background:#000000;}
QCheckBox::indicator:checked,QTableView::indicator:checked{background:#ffffff;border-color:#ffffff;}
QProgressBar{background:#000000;border:0;border-radius:2px;}
QProgressBar::chunk{background:#ffffff;border-radius:2px;}
'''

def label(text,kind='Body',wrap=True):
    w=QLabel(text);w.setObjectName(kind);w.setWordWrap(wrap);return w

def button(text,callback,primary=False):
    w=QPushButton(text);w.setCursor(Qt.PointingHandCursor);w.clicked.connect(callback)
    if primary:w.setObjectName('Primary')
    return w

def card():
    w=QFrame();w.setObjectName('Card');layout=QVBoxLayout(w);layout.setContentsMargins(25,23,25,23);layout.setSpacing(13);return w,layout

def page():
    w=QWidget();layout=QVBoxLayout(w);layout.setContentsMargins(0,0,0,0);layout.setSpacing(19);return w,layout

class DeviceArt(QWidget):
    def __init__(self):
        super().__init__();from device_model import profile;self.profile=profile();self.setMinimumSize(230,245);self.phone=QPixmap(str(ROOT/'assets'/'iphone-4.png'));self.web=None
        if QApplication.instance() and QApplication.platformName()!='offscreen':
            self.web=make_view(self,self.use_fallback)
            if self.web:
                layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.addWidget(self.web);self.web.loadFinished.connect(lambda ok:self.apply_profile() if ok else None)
        self.setToolTip('3D iPhone · drag to rotate · Space or Pause stops rotation')
        self.setAccessibleName('Photorealistic black iPhone 4 with Apple logo')
    def set_device(self,product):
        from device_model import profile
        self.profile=profile(product);self.setAccessibleName('Illustrative 3D '+self.profile['family']+' '+self.profile['product']);self.setToolTip('Illustrative '+self.profile['family']+' model · drag to rotate');self.apply_profile();self.update()
    def apply_profile(self):
        if self.web:self.web.page().runJavaScript('window.setDeviceModel && window.setDeviceModel('+json.dumps(self.profile)+')')
    def use_fallback(self):
        if self.web:self.web.hide()
        self.setToolTip('3D renderer unavailable; showing a static device preview.');self.update()
    def hideEvent(self,event):
        if self.web:self.web.page().runJavaScript('window.setPhoneActive && window.setPhoneActive(false)')
        super().hideEvent(event)
    def showEvent(self,event):
        if self.web:self.web.page().runJavaScript('window.setPhoneActive && window.setPhoneActive(true)')
        super().showEvent(event)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.profile['family']=='iPad':
            width=min(self.width()*.75,self.height()*.65);height=width*1.36;x=(self.width()-width)/2;y=(self.height()-height)/2;p.setPen(QPen(QColor('#999999'),2));p.setBrush(QColor('#111111'));p.drawRoundedRect(QRectF(x,y,width,height),14,14);p.setPen(QPen(QColor('#333333'),1));p.setBrush(QColor('#000000'));p.drawRoundedRect(QRectF(x+10,y+17,width-20,height-34),6,6)
        elif not self.phone.isNull():
            image=self.phone.scaled(self.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation)
            p.drawPixmap((self.width()-image.width())//2,(self.height()-image.height())//2,image)
        p.end()

class Window(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('Legacy iOS Kit · Linux UI');self.resize(1320,870);self.setMinimumSize(1060,720);self.args='';self.device='';self.ecid='';self.current_workflow=None
        root=QWidget();root.setObjectName('Root');self.setCentralWidget(root);outer=QHBoxLayout(root);outer.setContentsMargins(17,17,23,17);outer.setSpacing(29)
        side=QFrame();side.setObjectName('Side');side.setFixedWidth(224);sl=QVBoxLayout(side);sl.setContentsMargins(17,26,17,19);sl.setSpacing(8)
        sl.addWidget(label('LEGACY iOS','Brand'));sl.addWidget(label('LINUX WORKSPACE','Eyebrow'));sl.addSpacing(32);self.nav=[]
        self.stack=QStackedWidget()
        for i,text in enumerate(('Overview','Workflows','Session','Files','Setup','About')):
            b=button(text,lambda checked=False,j=i:self.navigate(j));b.setObjectName('Nav');b.setCheckable(True);self.nav.append(b);sl.addWidget(b)
        sl.addStretch();sl.addWidget(label('ORIGINAL ENGINE','Eyebrow'));sl.addWidget(label('Linux / macOS toolkit\nLinux GUI frontend','Body'));sl.addSpacing(8)
        self.state_badge=label('Ready to prepare','Pill');sl.addWidget(self.state_badge);outer.addWidget(side)
        right=QVBoxLayout();right.setContentsMargins(0,7,0,0);right.setSpacing(23)
        header=QHBoxLayout();self.title=label('Overview','Title');header.addWidget(self.title);header.addStretch();header.addWidget(label('LOCAL WORKSPACE','Eyebrow'));right.addLayout(header);right.addWidget(self.stack,1);outer.addLayout(right,1)
        self.terminal=Terminal();self.terminal.finished.connect(self.session_finished)
        self.build_home();self.build_workflows();self.build_session();self.build_files();self.build_setup();self.build_about();self.navigate(0)
        self.statusBar().showMessage('No device changes occur automatically. Original engine checks and prompts are preserved.')
    def navigate(self,index):
        self.stack.setCurrentIndex(index);self.title.setText(('Overview','Workflows','Session','Files','Setup','About')[index])
        for i,b in enumerate(self.nav):b.setChecked(i==index)
    def scroll_page(self,w):
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(w);self.stack.addWidget(scroll)
    def build_home(self):
        w,v=page();hero,h=card();row=QHBoxLayout();copy=QVBoxLayout();copy.addWidget(label('THE ORIGINAL TOOLKIT. A NEW WORKSPACE.','Eyebrow'));copy.addWidget(label('Old devices.\nNew possibilities.','HeroTitle'));copy.addWidget(label('Restore, save signatures, jailbreak and explore.\nA clean Linux interface around the original Legacy iOS Kit engine.','Subtitle'));copy.addSpacing(12)
        buttons=QHBoxLayout();buttons.addWidget(button('Open original toolkit',lambda:self.launch(None),True));buttons.addWidget(button('Choose a workflow',lambda:self.navigate(1)));buttons.addStretch();copy.addLayout(buttons);row.addLayout(copy,2);row.addWidget(DeviceArt(),1);h.addLayout(row);v.addWidget(hero)
        line=QHBoxLayout()
        for title,body in [('Original workflows','The supplied engine runs unchanged.'),('Real terminal','Interactive menus and sudo prompts.'),('Your local files','Keep firmware and saved blobs together.')]:
            c,l=card();l.addWidget(label(title,'CardTitle'));l.addWidget(label(body));line.addWidget(c)
        v.addLayout(line);v.addWidget(label('PICK UP WHERE YOU NEED TO','Eyebrow'))
        quick=QGridLayout()
        for n,index in enumerate((0,1,3,5)):
            wf=WORKFLOWS[index];c,l=card();l.addWidget(label(wf.name,'CardTitle'));l.addWidget(label(wf.subtitle));l.addWidget(button('Explore workflow  >',lambda checked=False,i=index:self.choose_workflow(i)));quick.addWidget(c,n//2,n%2)
        v.addLayout(quick);v.addWidget(label('Available operations depend on your device, firmware and upstream support. This GUI does not expand the engine’s compatibility.','Body'));v.addStretch();self.scroll_page(w)
    def choose_workflow(self,i):self.workflow_list.setCurrentRow(i);self.navigate(1)
    def build_workflows(self):
        w,v=page();v.addWidget(label('Choose a task. Keep the original engine’s device checks and prompts.','Subtitle'));row=QHBoxLayout();self.workflow_list=QListWidget();self.workflow_list.setFixedWidth(235)
        for wf in WORKFLOWS:self.workflow_list.addItem(wf.name)
        row.addWidget(self.workflow_list);c,l=card();self.wf_title=label('','Title');self.wf_sub=label('','Subtitle');self.wf_details=label('');self.wf_route=label('','Pill');l.addWidget(self.wf_title);l.addWidget(self.wf_sub);l.addSpacing(12);l.addWidget(self.wf_details);l.addWidget(self.wf_route);l.addStretch();l.addWidget(button('Launch workflow',self.launch_selected,True));l.addWidget(button('Advanced original options',self.advanced));l.addWidget(label('Some categories open the main engine menu. Select the named task there; no undocumented automatic menu selection is used.'));row.addWidget(c,1);v.addLayout(row,1);self.stack.addWidget(w);self.workflow_list.currentRowChanged.connect(self.update_workflow);self.workflow_list.setCurrentRow(0)
    def update_workflow(self,i):
        wf=WORKFLOWS[i];self.wf_title.setText(wf.name);self.wf_sub.setText(wf.subtitle);self.wf_details.setText(wf.details);self.wf_route.setText(wf.route)
    def launch_selected(self):self.launch(WORKFLOWS[self.workflow_list.currentRow()])
    def advanced(self):
        d=QDialog(self);d.setWindowTitle('Original engine options');d.resize(650,430);v=QVBoxLayout(d);v.addWidget(label('Advanced options','CardTitle'));v.addWidget(label('These are passed directly to the original script as argument values. They can change restore behavior. Leave them blank for automatic device detection.'))
        form=QFormLayout();dev=QLineEdit(self.device);dev.setPlaceholderText('Optional · iPhone5,1');ecid=QLineEdit(self.ecid);ecid.setPlaceholderText('Optional · decimal or 0x hexadecimal');extra=QLineEdit(self.args);extra.setPlaceholderText('For example: --old-menu --debug');form.addRow('Product identifier',dev);form.addRow('ECID',ecid);form.addRow('Extra arguments',extra);v.addLayout(form)
        options=label('Documented options:\n'+'  '.join(sorted(documented_options())));options.setTextInteractionFlags(Qt.TextSelectableByMouse);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(options);v.addWidget(scroll)
        controls=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel);controls.accepted.connect(d.accept);controls.rejected.connect(d.reject);v.addWidget(controls)
        if d.exec()==QDialog.Accepted:
            try:build_command(WORKFLOWS[self.workflow_list.currentRow()],extra.text(),dev.text().strip(),ecid.text().strip())
            except ValueError as e:QMessageBox.warning(self,'Invalid options',str(e));return
            self.args=extra.text();self.device=dev.text().strip();self.ecid=ecid.text().strip();self.statusBar().showMessage('Advanced options saved. They apply to the next session only.')
    def build_session(self):
        w,v=page();toolbar=QHBoxLayout();self.session_label=label('No active session','CardTitle');toolbar.addWidget(self.session_label);toolbar.addStretch();toolbar.addWidget(button('Save visible output',self.save_output));toolbar.addWidget(button('Interrupt…',self.interrupt));v.addLayout(toolbar);v.addWidget(label('Arrow keys select · Enter confirms · type directly for prompts · Ctrl+Shift+C / V copies and pastes','Subtitle'));v.addWidget(self.terminal,1);v.addWidget(label('Never interrupt a restore casually. The original engine may request your sudo password; terminal echo is controlled by the engine.'));self.stack.addWidget(w)
    def build_files(self):
        w,v=page();v.addWidget(label('Firmware, signatures and saved output. Everything stays on your machine.','Subtitle'));c,l=card();l.addWidget(label('Inspect a firmware file','CardTitle'));l.addWidget(label('Read an IPSW BuildManifest without extracting firmware or starting a device operation. This is metadata inspection, not signing verification.'));l.addWidget(button('Choose IPSW',self.inspect_ipsw,True));self.file_info=label('No firmware selected.');self.file_info.setTextInteractionFlags(Qt.TextSelectableByMouse);l.addWidget(self.file_info);v.addWidget(c)
        for title,detail,path in [('Original engine','Scripts, resources and bundled upstream tools.',ENGINE),('Saved files','The engine creates this folder for saved SHSH, backups and other output.',ENGINE/'saved')]:
            c,l=card();l.addWidget(label(title,'CardTitle'));l.addWidget(label(detail));l.addWidget(button('Open folder  >',lambda checked=False,p=path:self.open_folder(p)));v.addWidget(c)
        v.addStretch();self.scroll_page(w)
    def inspect_ipsw(self):
        name,_=QFileDialog.getOpenFileName(self,'Choose IPSW',str(Path.home()),'Apple firmware (*.ipsw);;ZIP archives (*.zip)')
        if not name:return
        try:
            with zipfile.ZipFile(name) as z:
                entry=z.getinfo('BuildManifest.plist')
                if entry.file_size>32*1024*1024:raise ValueError('Manifest exceeds the 32 MB inspection limit.')
                data=ET.fromstring(z.read(entry))
                def value(key):
                    for dictionary in data.iter('dict'):
                        nodes=list(dictionary)
                        for i,node in enumerate(nodes[:-1]):
                            if node.tag=='key' and node.text==key:return ', '.join(t.strip() for t in nodes[i+1].itertext() if t.strip())
                    return 'Unknown'
                info=f'{Path(name).name}\n\niOS: {value("ProductVersion")}\nBuild: {value("ProductBuildVersion")}\nDevices: {value("SupportedProductTypes")}\n\nPath: {name}'
            self.file_info.setText(info)
        except Exception as e:QMessageBox.warning(self,'Inspection failed',str(e))
    def open_folder(self,path):
        if not path.exists():QMessageBox.information(self,'Folder not created yet','The engine has not created this folder yet.');return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
    def build_setup(self):
        w,v=page();v.addWidget(label('A quick check before working with your device.','Subtitle'));self.check_card,self.check_layout=card();v.addWidget(self.check_card);v.addWidget(button('Refresh checks',self.refresh_checks));c,l=card();l.addWidget(label('First run','CardTitle'));l.addWidget(label('Use a supported Linux distribution in a real Linux session. Run this GUI as your normal user. The original engine installs/checks its own device-tool dependencies and requests sudo when needed. Connect your device directly with a reliable USB cable. Back up before making changes.'));l.addWidget(label('Qt GUI dependencies are installed by setup-linux.sh. The original engine can download additional tools and firmware; internet access may be required. A Linux UI does not make unsupported USB hardware, devices or firmware compatible.'));v.addWidget(c);v.addStretch();self.scroll_page(w);self.refresh_checks()
    def refresh_checks(self):
        while self.check_layout.count():
            item=self.check_layout.takeAt(0)
            if item.widget():item.widget().deleteLater()
        for name,ok,detail in readiness():
            self.check_layout.addWidget(label(('' if ok else '')+name+(' · ready' if ok else ' · check required'),'CardTitle'));self.check_layout.addWidget(label(detail))
    def build_about(self):
        w,v=page();c,l=card();l.addWidget(label('Legacy iOS Kit · Linux UI','Title'));l.addWidget(label('An independent graphical frontend for LukeZGD’s original Legacy iOS Kit. The engine is bundled unchanged. The UI uses Qt for Python and a real Linux PTY to preserve interactive engine behavior.'));l.addWidget(label('The full original main menu is available. This is not a rewrite of every operation into graphical controls, and no new device compatibility is claimed. Existing device/firmware limits and original prompts still apply.'));l.addWidget(button('Open upstream documentation',lambda:QDesktopServices.openUrl(QUrl('https://github.com/LukeZGD/Legacy-iOS-Kit/wiki'))));l.addWidget(label('GPL-3.0 · Upstream license and attribution included.\nQt for Python and pyte retain their respective licenses.'));v.addWidget(c);v.addStretch();self.scroll_page(w)
    def launch(self,wf):
        if self.terminal.running():self.navigate(2);QMessageBox.information(self,'Session already running','Finish the active session before launching another.');return
        if platform.system()!='Linux':QMessageBox.information(self,'Linux required','This is a Linux application. The Windows preview cannot run the original device engine. Extract the Linux package onto a supported Linux system.');return
        if hasattr(os,'geteuid') and os.geteuid()==0:QMessageBox.warning(self,'Use your normal account','Do not run the GUI as root. The original engine asks for sudo itself.');return
        missing=[name for name,ok,_ in readiness() if not ok and name in ('Original engine','Bash')]
        if missing:QMessageBox.warning(self,'Setup required','Missing: '+', '.join(missing)+'. Open Setup for details.');self.navigate(4);return
        workflow=wf or type('OriginalMenu',(),{'name':'Original toolkit','flags':()})()
        try:command=build_command(workflow,self.args,self.device,self.ecid)
        except Exception as e:QMessageBox.warning(self,'Cannot prepare session',str(e));return
        if QMessageBox.question(self,'Launch original engine','The original engine can restore, erase or modify a device after its own prompts. Read those prompts carefully and keep a backup.\n\nOpen '+workflow.name+'?',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        try:
            for path in (ENGINE/'bin').rglob('*'):
                if path.is_file():
                    with path.open('rb') as f:magic=f.read(4)
                    if magic.startswith((b'\x7fELF',b'#!')):path.chmod(path.stat().st_mode|0o111)
            self.terminal.start(command,ENGINE);self.session_label.setText(workflow.name);self.state_badge.setText('Session running');self.navigate(2)
        except Exception as e:QMessageBox.critical(self,'Engine could not start',str(e))
    def session_finished(self,code):self.state_badge.setText('Session finished');self.statusBar().showMessage(f'Original engine exited with code {code}. Review the terminal output; exit status alone does not prove a restore succeeded.')
    def interrupt(self):
        if not self.terminal.running():return
        if QMessageBox.warning(self,'Interrupt operation?','Interrupting a restore can leave a device in recovery or an unusable state. Only interrupt if you intend to stop the original process.',QMessageBox.Yes|QMessageBox.No)==QMessageBox.Yes:self.terminal.interrupt()
    def save_output(self):
        name,_=QFileDialog.getSaveFileName(self,'Save visible terminal output','legacy-ios-output.txt','Text (*.txt)')
        if name:
            try:Path(name).write_text(self.terminal.toPlainText(),encoding='utf-8')
            except OSError as e:QMessageBox.warning(self,'Could not save',str(e))
    def closeEvent(self,event):
        if self.terminal.running():event.ignore();QMessageBox.warning(self,'Session still running','Complete the session, or deliberately interrupt it from Session, before closing the UI.');return
        super().closeEvent(event)

def main():
    app=QApplication(sys.argv);[QFontDatabase.addApplicationFont(str(p)) for p in (ROOT/'assets'/'fonts').glob('*.ttf')];app.setFont(QFont('Ubuntu',11));app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setWindowIcon(QIcon(str(ROOT/'assets'/'iphone-4.png')));from manager import DeviceManager;win=DeviceManager();win.show()
    if '--preview-image' in sys.argv:
        output=Path(sys.argv[sys.argv.index('--preview-image')+1]);QTimer.singleShot(250,lambda:(win.grab().save(str(output)),app.quit()))
    return app.exec()
if __name__=='__main__':raise SystemExit(main())
