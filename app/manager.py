"""Graphical device-manager pages. Device operations are forms, tables and reports."""
import json,platform,plistlib,time
from pathlib import Path
from PySide6.QtCore import Qt,QObject,Signal,QRunnable,QThreadPool,QTimer
from PySide6.QtGui import QPixmap,QImage
from PySide6.QtWidgets import (QMainWindow,QWidget,QFrame,QLabel,QPushButton,QHBoxLayout,QVBoxLayout,QGridLayout,QListWidget,QStackedWidget,QScrollArea,QFileDialog,QMessageBox,QComboBox,QTableWidget,QTableWidgetItem,QHeaderView,QPlainTextEdit,QLineEdit,QDoubleSpinBox,QFormLayout,QProgressBar)
from main import ROOT,ENGINE,DeviceArt,Window as LegacyWindow,label,button,card,page
from device_backend import Runner,BackendError,flatten,firmware_info,firmware_match,valid_udid

CAPABILITIES=[
 ('Crash-report export','Integrated when supported','Copies via idevicecrashreport --keep; device originals retained.'),
 ('Local backup catalog','Integrated locally','Reads bounded metadata; does not verify complete backup contents.'),
 ('checkra1n workflow','Integrated with official binary','Host/USB checks, verified download, interactive session and post-connection checks. Hardware restrictions remain; no active-jailbreak verdict.'),
 ('Batch IPSW downloads','Integrated','Multi-version queue from Apple HTTPS servers using IPSW.me catalog metadata; size/checksum verification and user-selected destination. Does not restore firmware.'),
 ('Device-family 3D preview','Integrated when WebGL is available','Illustrative phone/iPad/iPod model selected from the reported product ID, not an exact hardware scan.'),
 ('Live USB mode','Integrated on Linux','Observed DFU/recovery/Apple USB status; multiple attached devices may be ambiguous.'),
 ('Genuine 3uTools app access','Separate installed application','Opens the official installed Linux app; no private 3uTools SDK/engine is embedded.'),
 ('Device information','Integrated','Structured read-only device service report.'),
 ('Battery charge / cycles / capacity','Integrated when reported','Missing measurements remain unavailable; no invented health score.'),
 ('Storage report','Integrated when reported','Reported capacities and free space from lockdown.'),
 ('Diagnostics','Integrated when reported','Original device diagnostics service data; not a 3uTools authenticity report.'),
 ('Apps: list, install, remove','Integrated','Requires pairing, device support and valid application signing.'),
 ('Backup / restore','Integrated','Native idevicebackup2; encrypted/password workflows are not exposed.'),
 ('Recovery entry / exit','Integrated','Normal UDID for entry, explicit ECID for exit.'),
 ('Screenshot','Integrated when supported','Requires the device screenshot service; not live mirroring.'),
 ('Reboot / shutdown','Integrated','Explicit target and confirmation.'),
 ('IPSW inspection / model match','Integrated','Does not verify Apple signing, SEP/baseband or downgrade eligibility.'),
 ('Ringtone creation','Integrated locally','Requires ffmpeg. Device ringtone import is not implemented.'),
 ('Image compression / conversion','Integrated locally','Writes a new file; no automatic photo-library synchronization.'),
 ('Legacy OTA / SHSH / powdersn0w / jailbreak','Advanced engine only','Original workflows still use the upstream interactive engine. Not converted into native forms yet.'),
 ('SSH ramdisk / onboard blobs / TrollStore','Advanced engine only','Original device/firmware restrictions remain.'),
 ('AFC media / app documents export','Integrated read-only','Browse and export media/DCIM and allowed app Documents through ifuse. No music-library synchronization or arbitrary private app access.'),
 ('Contacts / messages / deduplication','Not integrated','No private contacts or messaging service integration is implemented.'),
 ('3uTools verification / replacement-part scoring','Unavailable','Proprietary comparison databases/algorithms are not included. No genuine/refurbished verdict is produced.'),
 ('Touch, cameras, Face ID and accessory tests','Not automated','No device-side test agent or private diagnostics implementation is included.'),
 ('Battery repair / Error 1110 repair / deep clean','Unavailable','No implementation of proprietary repair/flash routines.'),
 ('App marketplace / Apple-ID-free downloads','Unavailable','No 3uTools marketplace or signing service is included.'),
 ('Screen mirroring / recording / AirPlayer','Not integrated','A saved screenshot is not real-time screen access.'),
 ('Virtual location / stop updates / batch activate-erase','Not integrated','No controls are exposed for these operations.'),
 ('IPA signing / IPCC / profiles / boot-sector backup','Not integrated','Requires separate signing and device-specific workflows.'),
 ('Audio tag editing / format tools / label printing','Not integrated','Only local ringtone and image conversion are implemented.'),
]

class Signals(QObject):
 result=Signal(object);error=Signal(str);log=Signal(str);done=Signal()
class Work(QRunnable):
 def __init__(self,fn):super().__init__();self.fn=fn;self.signals=Signals()
 def run(self):
  try:self.signals.result.emit(self.fn(Runner(self.signals.log.emit)))
  except Exception as e:self.signals.error.emit(str(e))
  finally:self.signals.done.emit()

def table(headers):
 t=QTableWidget(0,len(headers));t.setHorizontalHeaderLabels(headers);t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);t.verticalHeader().hide();t.setAlternatingRowColors(False);t.setEditTriggers(QTableWidget.NoEditTriggers);t.setSelectionBehavior(QTableWidget.SelectRows);t.setSelectionMode(QTableWidget.SingleSelection);return t

def rows(t,values):
 t.setRowCount(len(values))
 for i,row in enumerate(values):
  for j,value in enumerate(row):
   item=QTableWidgetItem('Not reported' if value is None else str(value));item.setToolTip(item.text());t.setItem(i,j,item)

def metrics(data):
 return [(k,', '.join(map(str,v)) if isinstance(v,list) else v) for k,v in data.items()]

class DeviceManager(QMainWindow):
 def __init__(self):
  super().__init__();self.setWindowTitle('Legacy iOS · Device workspace');self.resize(1360,900);self.setMinimumSize(1100,740);self.busy=False;self.worker=None;self.legacy=None;self.device_info={};self.app_records=[];self.reports={};self.firmware={};self.full_info=False;self.pool=QThreadPool(self);self.pool.setMaxThreadCount(1)
  self.names=['Device','Health','Apps','Backup','Firmware','Recovery','Tools','Files & Photos','Features','Activity','AI Assistant','checkra1n','Settings'];self.nav=[]
  root=QWidget();root.setObjectName('Root');self.setCentralWidget(root);outer=QHBoxLayout(root);outer.setContentsMargins(17,17,23,17);outer.setSpacing(26)
  side=QFrame();side.setObjectName('Side');side.setFixedWidth(221);sl=QVBoxLayout(side);sl.setContentsMargins(17,25,17,20);sl.setSpacing(4);sl.addWidget(label('LEGACY iOS','Brand'));sl.addWidget(label('DEVICE WORKSPACE','Eyebrow'));sl.addSpacing(24);nav_widget=QWidget();nav_layout=QVBoxLayout(nav_widget);nav_layout.setContentsMargins(0,0,0,0);nav_layout.setSpacing(4);nav_scroll=QScrollArea();nav_scroll.setWidgetResizable(True);nav_scroll.setFrameShape(QFrame.NoFrame);nav_scroll.setWidget(nav_widget);sl.addWidget(nav_scroll,1)
  for i,name in enumerate(self.names):
   b=button(name.replace('&','&&'),lambda checked=False,j=i:self.navigate(j));b.setObjectName('Nav');b.setCheckable(True);nav_layout.addWidget(b);self.nav.append(b)
  nav_layout.addStretch();sl.addWidget(label('LOCAL · LINUX','Eyebrow'));sl.addWidget(label('Open device services.\nOriginal legacy engine.'));outer.addWidget(side)
  right=QVBoxLayout();right.setContentsMargins(0,4,0,0);right.setSpacing(17);header=QHBoxLayout();self.title=label('Device','Title');header.addWidget(self.title);header.addStretch();self.usb_badge=label('USB · checking','Pill');header.addWidget(self.usb_badge);self.device_picker=QComboBox();self.device_picker.setMinimumWidth(235);self.device_picker.setPlaceholderText('Select device');self.device_picker.currentIndexChanged.connect(self.selected_changed);header.addWidget(self.device_picker);self.refresh_button=button('Connect',self.discover);header.addWidget(self.refresh_button);right.addLayout(header)
  self.operation=QProgressBar();self.operation.setRange(0,0);self.operation.setFixedHeight(5);self.operation.hide();right.addWidget(self.operation)
  self.stack=QStackedWidget();right.addWidget(self.stack,1);outer.addLayout(right,1)
  self.logbox=QPlainTextEdit();self.logbox.setObjectName('Terminal');self.logbox.setReadOnly(True)
  self.build_device();self.build_diagnostics();self.build_apps();self.build_backups();self.build_firmware();self.build_recovery();self.build_media();self.build_files();self.build_capabilities();self.build_activity();self.build_assistant();self.build_checkra1n();self.build_setup();self.navigate(0)
  self.statusBar().showMessage('Connect your iPhone to begin.')
  self._last_usb_mode=None;self.usb_timer=QTimer(self);self.usb_timer.setInterval(1500);self.usb_timer.timeout.connect(self.update_usb_mode);self.update_usb_mode();self.usb_timer.start()
  if platform.system()=='Linux':QTimer.singleShot(400,self.discover)
 def update_usb_mode(self):
  from checkra1n_backend import usb_modes
  data=usb_modes();mode=data['USB mode'];self.usb_badge.setToolTip(mode+' · Observed Apple USB devices; multiple connected devices are not uniquely identified.')
  if 'DFU' in mode and 'Recovery' in mode:title='Multiple USB modes'
  elif 'DFU' in mode:title='DFU mode'
  elif 'Recovery' in mode:title='Recovery mode'
  elif 'No Apple' in mode:title='Disconnected'
  elif mode=='Requires Linux':title='USB · Linux required'
  else:title='Apple USB detected'
  self.usb_badge.setText(title)
  if mode!=self._last_usb_mode and title in ('DFU mode','Recovery mode'):
   self.device_note.setText(title+' detected. Normal-mode services are unavailable until the device reconnects normally.')
  elif mode!=self._last_usb_mode and title=='Disconnected' and self.device_info:self.device_note.setText('Device disconnected. Showing the last-read device information.')
  self._last_usb_mode=mode
 def navigate(self,index):
  self.stack.setCurrentIndex(index);self.title.setText(self.names[index])
  for i,b in enumerate(self.nav):b.setChecked(i==index)
 def addpage(self,w,scroll=False):
  if scroll:s=QScrollArea();s.setWidgetResizable(True);s.setWidget(w);self.stack.addWidget(s)
  else:self.stack.addWidget(w)
 def log(self,text):self.logbox.appendPlainText(time.strftime('%H:%M:%S')+'  '+text)
 def selected(self):return valid_udid(self.device_picker.currentData())
 def selected_changed(self):
  self.device_info={};self.app_records=[];self.reports={};rows(self.info_table,[]);rows(self.diag_table,[]);rows(self.battery_table,[]);rows(self.apps_table,[])
  for widget in self.stat_values:widget.setText('—')
  self.show_overview({});self.device_art.set_device('')
  self.device_name.setText('Your iPhone.\nAll in one place.');self.device_note.setText('Connect your iPhone, then refresh its details.')
 def job(self,name,fn,callback=None,progress=None):
  if self.busy or self.checkra1n_running() or (self.legacy and self.legacy.terminal.running()):QMessageBox.information(self,'Operation active','Finish the current operation before starting another.');return
  self.busy=True;self.operation.show();self.device_picker.setEnabled(False);self.refresh_button.setEnabled(False);self.statusBar().showMessage(name+'…');self.log(name+' started');w=Work(fn);self.worker=w
  def result(data):
   self.reports[name]=data
   if callback:callback(data)
   self.statusBar().showMessage(name+' · done.');self.log(name+' completed')
  def error(text):self.statusBar().showMessage(name+' failed');self.log(name+' failed: '+text);QMessageBox.warning(self,name,text)
  def done():self.busy=False;self.operation.hide();self.device_picker.setEnabled(True);self.refresh_button.setEnabled(True);self.worker=None
  w.signals.result.connect(result);w.signals.error.connect(error);w.signals.log.connect(self.log);w.signals.done.connect(done)
  if progress:w.signals.log.connect(progress)
  self.pool.start(w)
 def target_job(self,name,fn,callback=None,warning=None):
  if self.busy or self.checkra1n_running() or (self.legacy and self.legacy.terminal.running()):QMessageBox.information(self,'Operation active','Finish the current operation first.');return
  try:udid=self.selected()
  except BackendError as e:QMessageBox.information(self,'Select device',str(e));return
  if warning and QMessageBox.warning(self,name,warning+'\n\nTarget UDID: '+udid+'\n\nContinue?',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
  self.job(name,lambda r:fn(r,udid),callback)
 def discover(self):
  def got(items):
   previous=self.device_picker.currentData();self.device_picker.clear()
   for udid in items:self.device_picker.addItem('Device '+str(items.index(udid)+1)+' · '+udid[-6:],udid)
   if previous in items:self.device_picker.setCurrentIndex(items.index(previous))
   self.statusBar().showMessage(f'{len(items)} device(s) found. Choose one, then Refresh.')
  self.job('Discover devices',lambda r:r.discover(),got)
 def build_device(self):
  w,v=page();hero,h=card();row=QHBoxLayout();copy=QVBoxLayout();copy.addWidget(label('YOUR IPHONE. YOUR TOOLS.','Eyebrow'));self.device_name=label('Your iPhone.\nAll in one place.','HeroTitle');copy.addWidget(self.device_name);self.device_note=label('Connect with USB. Unlock your iPhone and tap Trust when asked.','Subtitle');copy.addWidget(self.device_note);actions=QHBoxLayout();actions.addWidget(button('Refresh',self.load_device,True));actions.addWidget(button('Trust',lambda:self.target_job('Pair device',lambda r,u:r.pair(u),warning='Create a host pairing. Confirm Trust on the device when prompted.')));actions.addStretch();copy.addLayout(actions);row.addLayout(copy,3);self.device_art=DeviceArt();row.addWidget(self.device_art,1);h.addLayout(row);v.addWidget(hero)
  line=QHBoxLayout();self.stat_values=[]
  for name in ('Model','iOS version','Battery charge','Available storage'):
   c,l=card();l.addWidget(label(name,'Eyebrow'));value=label('—','CardTitle');self.stat_values.append(value);l.addWidget(value);line.addWidget(c)
  v.addLayout(line)
  overview_grid=QGridLayout();overview_grid.setSpacing(14);self.overview_values={};self.overview_meters={}
  groups=[('Battery',('Battery charge','Charging','Charge cycles','Design capacity','Full-charge capacity','Capacity ratio')),('Storage & wireless',('Data capacity','Used data','Free data','Wi-Fi address','Bluetooth address','Baseband version')),('Hardware',('Product type','Hardware model','Model number','Serial number','Chip ID','Device color')),('System',('iOS version','Build number','Activation','Device class','Region','Time zone'))]
  for index,(title,keys) in enumerate(groups):
   c,l=card();l.addWidget(label(title,'CardTitle'))
   if index<2:
    meter=QProgressBar();meter.setRange(0,100);meter.setFixedHeight(10);meter.setTextVisible(False);meter.hide();l.addWidget(meter);self.overview_meters[title]=meter
   for key in keys:
    entry=QHBoxLayout();entry.addWidget(label(key,'Body'));entry.addStretch();value=label('Not reported');value.setTextInteractionFlags(Qt.TextSelectableByMouse);value.setAlignment(Qt.AlignRight);entry.addWidget(value);l.addLayout(entry);self.overview_values[key]=value
   overview_grid.addWidget(c,index//2,index%2)
  v.addLayout(overview_grid);self.overview_note=label('Connect your device and press Refresh to load its information.','Subtitle');v.addWidget(self.overview_note)
  quick=QHBoxLayout()
  for title,index in [('Battery details',1),('Manage apps',2),('Back up device',3),('Device tools',6)]:quick.addWidget(button(title,lambda checked=False,i=index:self.navigate(i)))
  v.addLayout(quick);v.addWidget(label('DEVICE DETAILS','Eyebrow'));self.info_table=table(['Device field','Reported value']);self.info_table.setMinimumHeight(280);v.addWidget(self.info_table);tools=QHBoxLayout();tools.addWidget(button('Save report',lambda:self.export_report('Device information')));self.details_button=button('More details',self.toggle_details);tools.addWidget(self.details_button);tools.addStretch();v.addLayout(tools);v.addWidget(label('Values come from your device. Parts-authenticity checks are not included.'));self.addpage(w,True)
 def load_device(self):
  def task(r,u):
   data={'Device':r.info(u),'Unavailable':{}}
   for name,fn in [('Storage',r.storage),('Battery',r.battery)]:
    try:data[name]=fn(u)
    except BackendError as e:data['Unavailable'][name]=str(e)
   return data
  def got(data):
   info=data['Device'];self.device_info=info;self.device_art.set_device(info.get('ProductType',''));self.device_name.setText(str(info.get('DeviceName') or info.get('ProductType') or 'Connected device'));self.device_note.setText('Connected via USB · '+str(info.get('UniqueDeviceID') or self.device_picker.currentData()))
   vals=[info.get('ProductType'),info.get('ProductVersion'),None,None];bat=data.get('Battery',{}).get('Summary',{});charge=bat.get('Charge (%)');vals[2]=str(charge)+'%' if charge is not None else None
   storage=data.get('Storage',{});free=storage.get('TotalDataAvailable')
   if isinstance(free,(float,int)):vals[3]=f'{free/(1024**3):.1f} GiB'
   for widget,value in zip(self.stat_values,vals):widget.setText(str(value) if value is not None else 'Not reported')
   self.show_device_fields();self.show_overview(data)
  self.target_job('Device information',task,got)
 def show_overview(self,data):
  from dashboard import overview
  fields,charge,used=overview(data)
  for key,widget in self.overview_values.items():widget.setText(fields[key])
  for title,value in [('Battery',charge),('Storage & wireless',used)]:
   meter=self.overview_meters[title];meter.setVisible(value is not None)
   if value is not None:meter.setValue(round(value))
  errors=data.get('Unavailable',{})
  self.overview_note.setText(('Updated '+time.strftime('%H:%M:%S')+' · '+('Some services unavailable: '+', '.join(errors) if errors else 'Reported by your device.')) if data else 'Connect your device and press Refresh to load its information.')
 def toggle_details(self):
  self.full_info=not self.full_info;self.details_button.setText('Fewer details' if self.full_info else 'More details');self.show_device_fields()
 def show_device_fields(self):
  info=self.device_info
  if self.full_info:values=sorted(flatten(info).items())
  else:values=[(name,info.get(key,'Not reported')) for name,key in [('Name','DeviceName'),('Model','ProductType'),('iOS','ProductVersion'),('Build','BuildVersion'),('Serial','SerialNumber'),('Activation','ActivationState')]] if info else []
  rows(self.info_table,values)
 def build_diagnostics(self):
  w,v=page();v.addWidget(label('Battery and device diagnostics, with actual reported values. Unsupported fields stay unavailable.','Subtitle'));bar=QHBoxLayout();bar.addWidget(button('Read battery',lambda:self.target_job('Battery report',lambda r,u:r.battery(u),lambda d:rows(self.battery_table,metrics(d['Summary']))),True));bar.addWidget(button('Run service diagnostics',lambda:self.target_job('Service diagnostics',lambda r,u:r.diagnostics(u),lambda d:rows(self.diag_table,sorted(flatten(d).items())))));bar.addWidget(button('Export reports',lambda:self.export_report(None)));bar.addStretch();v.addLayout(bar);extras=QHBoxLayout();extras.addWidget(button('Read device services',lambda:self.target_job('Device service report',lambda r,u:r.services(u),lambda d:rows(self.diag_table,sorted(flatten(d).items())))));extras.addWidget(button('Export crash reports…',self.export_crash_reports));extras.addStretch();v.addLayout(extras);v.addWidget(label('BATTERY','Eyebrow'));self.battery_table=table(['Measurement','Reported / calculated value']);v.addWidget(self.battery_table,1);v.addWidget(label('DEVICE DIAGNOSTIC SERVICE','Eyebrow'));self.diag_table=table(['Diagnostic field','Reported value']);v.addWidget(self.diag_table,2);v.addWidget(label('Capacity ratio is calculated only when both full-charge and design capacity are reported. Temperature units are not guessed. Automated touch/camera/Face ID tests and 3uTools part-authenticity scoring are not implemented.'));self.addpage(w)
 def build_apps(self):
  w,v=page();v.addWidget(label('Manage apps through the device installation service. No marketplace or signature bypass is included.','Subtitle'));bar=QHBoxLayout();bar.addWidget(button('Refresh apps',lambda:self.target_job('Installed apps',lambda r,u:r.apps(u),self.show_apps),True));bar.addWidget(button('Install IPA…',self.install_ipa));bar.addWidget(button('Remove selected',self.remove_app));bar.addStretch();self.app_filter=QLineEdit();self.app_filter.setPlaceholderText('Filter apps');self.app_filter.textChanged.connect(self.filter_apps);bar.addWidget(self.app_filter);v.addLayout(bar);self.apps_table=table(['App','Version','Bundle identifier']);v.addWidget(self.apps_table,1);v.addWidget(button('Browse selected app’s shared documents',self.browse_app_documents));v.addWidget(label('IPA installation requires compatible device signing or an already configured AppSync environment. App removal can delete application data.'));self.addpage(w)
 def show_apps(self,records):self.app_records=records;self.filter_apps()
 def filter_apps(self):
  term=self.app_filter.text().lower();values=[]
  for d in self.app_records:
   row=[d.get('CFBundleDisplayName') or d.get('CFBundleName'),d.get('CFBundleShortVersionString') or d.get('CFBundleVersion'),d.get('CFBundleIdentifier')]
   if term in ' '.join(str(x) for x in row).lower():values.append(row)
  rows(self.apps_table,values)
 def install_ipa(self):
  path,_=QFileDialog.getOpenFileName(self,'Select signed IPA','','iOS apps (*.ipa)')
  if path:self.target_job('Install IPA',lambda r,u:r.install(u,path),warning='Install '+Path(path).name+' on the selected device?')
 def remove_app(self):
  i=self.apps_table.currentRow()
  if i<0:QMessageBox.information(self,'Select app','Select the app to remove.');return
  bundle=self.apps_table.item(i,2).text();self.target_job('Remove app',lambda r,u:r.uninstall(u,bundle),warning='Remove '+bundle+'? Its application data may be deleted.')
 def build_backups(self):
  w,v=page();v.addWidget(label('Create a full backup or restore an existing one. Progress is indeterminate when the backend does not provide a machine-readable percentage.','Subtitle'))
  for title,body,action,primary in [('Create backup','Choose a destination. Each backup gets a new dated folder.',self.create_backup,True),('Restore backup','Select the backup directory expected by idevicebackup2. Restoring can replace device data. Encrypted/password workflows are not handled here.',self.restore_backup,False),('Inspect backup locally','Read Info.plist and Manifest.plist metadata without connecting a device.',self.inspect_backup,False)]:
   c,l=card();l.addWidget(label(title,'CardTitle'));l.addWidget(label(body));l.addWidget(button(title+'…',action,primary));v.addWidget(c)
  self.backup_note=label('No backup operation has run.');v.addWidget(self.backup_note);v.addWidget(button('Scan local backup library…',self.scan_backups));self.backup_catalog_table=table(['Device','Model','iOS','Date','Encrypted','Snapshot','Folder']);self.backup_catalog_table.setMinimumHeight(220);v.addWidget(self.backup_catalog_table);v.addWidget(label('Catalog reads metadata only. Encryption and snapshot state are reported values, not a validation of backup content.'));v.addStretch();self.addpage(w,True)
 def scan_backups(self):
  folder=QFileDialog.getExistingDirectory(self,'Choose backup library parent folder')
  if not folder:return
  from backup_catalog import catalog
  self.job('Scan backup metadata',lambda r:catalog(folder),lambda data:rows(self.backup_catalog_table,[[item[key] for key in ('Device','Model','iOS','Date','Encrypted','Snapshot state','Folder')] for item in data]))
 def browse_app_documents(self):
  i=self.apps_table.currentRow()
  if i<0:QMessageBox.information(self,'Select app','Select an installed app first.');return
  self.media_mode.setCurrentIndex(1);self.media_app_id.setText(self.apps_table.item(i,2).text());self.navigate(self.names.index('Files & Photos'))
 def create_backup(self):
  p=QFileDialog.getExistingDirectory(self,'Backup destination')
  if p:self.target_job('Create backup',lambda r,u:r.backup(u,p),lambda d:self.backup_note.setText('Output folder: '+d['Folder']),warning='Create a backup containing personal device data in the chosen folder?')
 def restore_backup(self):
  p=QFileDialog.getExistingDirectory(self,'Existing backup directory')
  if p:self.target_job('Restore backup',lambda r,u:r.restore_backup(u,p),lambda d:self.backup_note.setText('Backend completed; inspect Activity and the device for the result.'),warning='Restore the backup from '+p+'? Current device data/settings may be replaced. This workflow has not been hardware-tested here.')
 def inspect_backup(self):
  p=QFileDialog.getExistingDirectory(self,'Choose backup folder containing Info.plist')
  if not p:return
  def read(r):
   data={}
   for name in ('Info.plist','Manifest.plist'):
    f=Path(p)/name
    if f.is_file():
     if f.stat().st_size>32*1024*1024:raise BackendError('Backup metadata exceeds the inspection limit.')
     d=plistlib.loads(f.read_bytes());data[name]={k:d.get(k) for k in ('Device Name','Product Type','Product Version','Last Backup Date','IsEncrypted','Date','Version') if k in d}
   if not data:raise BackendError('No supported backup metadata found in this folder.')
   return data
  self.job('Backup metadata',read,lambda d:self.backup_note.setText(json.dumps(d,indent=2,default=str)))
 def build_firmware(self):
  w,v=page();from ipsw_ui import build;v.addWidget(build(self));v.addWidget(label('Choose firmware and inspect its real manifest before making a restore plan.','Subtitle'));bar=QHBoxLayout();bar.addWidget(button('Choose IPSW…',self.choose_firmware,True));bar.addWidget(button('Compare product type',self.compare_firmware));bar.addWidget(button('Legacy restore engine…',self.open_legacy));bar.addStretch();v.addLayout(bar);self.fw_table=table(['Firmware field','Manifest value']);v.addWidget(self.fw_table,1);self.fw_note=label('No firmware selected.');v.addWidget(self.fw_note);v.addWidget(label('A product-type match is not proof of signing, SEP/baseband compatibility or restore eligibility. The original legacy restore pipelines have not yet been converted into graphical state machines; the advanced engine remains available separately.'));self.addpage(w,True)
 def choose_firmware(self):
  p,_=QFileDialog.getOpenFileName(self,'Select IPSW','','Apple firmware (*.ipsw)')
  if p:self.job('Firmware manifest',lambda r:firmware_info(p),self.show_firmware)
 def show_firmware(self,d):self.firmware=d;rows(self.fw_table,metrics(d));self.compare_firmware()
 def compare_firmware(self):self.fw_note.setText(firmware_match(self.firmware,self.device_info) if self.firmware else 'Choose an IPSW first.')
 def build_recovery(self):
  w,v=page();v.addWidget(label('Device-specific actions with explicit targets. Nothing here runs automatically.','Subtitle'));c,l=card();l.addWidget(label('Normal-mode device','CardTitle'));line=QHBoxLayout();line.addWidget(button('Enter recovery',lambda:self.target_job('Enter recovery',lambda r,u:r.enter_recovery(u),warning='Reboot the selected device into recovery mode?')));line.addWidget(button('Restart',lambda:self.target_job('Restart device',lambda r,u:r.reboot(u),warning='Restart this device?')));line.addWidget(button('Shut down',lambda:self.target_job('Shut down device',lambda r,u:r.shutdown(u),warning='Shut down this device?')));l.addLayout(line);v.addWidget(c)
  c,l=card();l.addWidget(label('Recovery-mode device','CardTitle'));l.addWidget(button('Read recovery information',lambda:self.job('Recovery information',lambda r:r.recovery_info(),lambda d:self.recovery_output.setPlainText(d))));self.ecid=QLineEdit();self.ecid.setPlaceholderText('Explicit recovery ECID · decimal or 0x-prefixed hex');l.addWidget(self.ecid);l.addWidget(button('Exit recovery',self.exit_recovery));v.addWidget(c);self.recovery_output=QPlainTextEdit();self.recovery_output.setObjectName('Terminal');self.recovery_output.setReadOnly(True);v.addWidget(self.recovery_output,1);self.addpage(w)
 def exit_recovery(self):
  e=self.ecid.text().strip()
  if QMessageBox.warning(self,'Exit recovery','Reboot recovery device with ECID '+e+' into normal mode?',QMessageBox.Yes|QMessageBox.No)==QMessageBox.Yes:self.job('Exit recovery',lambda r:r.exit_recovery(e),lambda d:self.recovery_output.setPlainText(d))
 def open_threeu(self):
  from official_tools import installed
  from PySide6.QtCore import QProcess
  path=installed()
  if not path:QMessageBox.information(self,'3uTools not installed','Install the genuine Linux app from https://www.3u.com/ first. This app does not contain its private engine.');return
  if QMessageBox.question(self,'Open genuine 3uTools','Open the installed official app in its own window?\n'+path,QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
  started=QProcess.startDetached(path,[])
  if not started[0]:QMessageBox.warning(self,'Could not open','The installed 3uTools app did not start.')
 def build_media(self):
  w,v=page();official,ol=card();ol.addWidget(label('Genuine 3uTools','CardTitle'));ol.addWidget(label('Open the separately installed official Linux app to use its own features. This workspace does not recreate or embed its private engine.'));ol.addWidget(button('Open installed 3uTools',self.open_threeu));ol.addWidget(button('Official download page',lambda:__import__('PySide6.QtGui',fromlist=['QDesktopServices']).QDesktopServices.openUrl(__import__('PySide6.QtCore',fromlist=['QUrl']).QUrl('https://www.3u.com/'))));v.addWidget(official);c,l=card();l.addWidget(label('Device screenshot','CardTitle'));l.addWidget(label('Save a screenshot through the device screenshot service. Availability depends on iOS and developer-service support.'));l.addWidget(button('Capture screenshot…',self.screenshot,True));v.addWidget(c)
  c,l=card();l.addWidget(label('Make a ringtone','CardTitle'));l.addWidget(label('Create a local AAC/M4R ringtone with ffmpeg. This does not import it into the device ringtone library.'));form=QFormLayout();self.ringtone_start=QDoubleSpinBox();self.ringtone_start.setRange(0,86400);self.ringtone_duration=QDoubleSpinBox();self.ringtone_duration.setRange(1,30);self.ringtone_duration.setValue(30);form.addRow('Start (seconds)',self.ringtone_start);form.addRow('Length (seconds)',self.ringtone_duration);l.addLayout(form);l.addWidget(button('Choose audio & convert…',self.ringtone));v.addWidget(c)
  c,l=card();l.addWidget(label('Compress / convert an image','CardTitle'));l.addWidget(label('Export a local image as a new JPEG. Existing files are preserved; this does not manage the device photo library.'));l.addWidget(button('Choose local image…',self.convert_image));v.addWidget(c);v.addStretch();self.addpage(w,True)
 def screenshot(self):
  p,_=QFileDialog.getSaveFileName(self,'Save screenshot','device-screen.tiff','Screenshot (*.tiff)')
  if p:self.target_job('Screenshot',lambda r,u:r.screenshot(u,p),lambda d:QMessageBox.information(self,'Screenshot saved',d['File']))
 def ringtone(self):
  source,_=QFileDialog.getOpenFileName(self,'Choose audio')
  if not source:return
  dest,_=QFileDialog.getSaveFileName(self,'Create ringtone','ringtone.m4r','Ringtone (*.m4r)')
  if dest:
   start,duration=self.ringtone_start.value(),self.ringtone_duration.value();self.job('Create ringtone',lambda r:r.ringtone(source,dest,start,duration))
 def convert_image(self):
  source,_=QFileDialog.getOpenFileName(self,'Choose image','','Images (*.png *.jpg *.jpeg *.webp *.bmp)')
  if not source:return
  dest,_=QFileDialog.getSaveFileName(self,'Export new JPEG','converted.jpg','JPEG (*.jpg)')
  if not dest:return
  if Path(dest).exists():QMessageBox.warning(self,'Existing file','Choose a new filename; existing files are preserved.');return
  image=QImage(source)
  if image.isNull() or not image.save(dest,'JPEG',85):QMessageBox.warning(self,'Conversion failed','Qt could not load or export this image.');return
  self.reports['Image conversion']={'Source':source,'Output':dest,'Quality':85};QMessageBox.information(self,'Image exported',dest)
 def build_files(self):
  from media_ui import build
  self.addpage(build(self))
 def export_crash_reports(self):
  path=QFileDialog.getExistingDirectory(self,'Choose a folder for copied crash reports')
  if path:self.target_job('Copy crash reports',lambda r,u:r.crash_reports(u,path),lambda data:QMessageBox.information(self,'Crash reports copied',data['Folder']))
 def build_capabilities(self):
  w,v=page();v.addWidget(label('An honest feature inventory: integrated functions, advanced engine workflows, and proprietary or missing capabilities.','Subtitle'));t=table(['Capability','Status','Details']);rows(t,CAPABILITIES);t.setWordWrap(True);t.resizeRowsToContents();v.addWidget(t,1);v.addWidget(label('This application does not contain 3uTools software, its verification database, app marketplace or private repair algorithms. It uses independent open device-service implementations.'));self.addpage(w)
 def build_activity(self):
  w,v=page();v.addWidget(label('Operation history is secondary to the graphical pages. No terminal input is required for integrated functions.','Subtitle'));v.addWidget(self.logbox,1);v.addWidget(button('Export reports',lambda:self.export_report(None)));self.addpage(w)
 def build_checkra1n(self):
  self.checkra1n_session=None
  from checkra1n_ui import build
  self.addpage(build(self),True)
 def checkra1n_running(self):return self.checkra1n_session is not None and self.checkra1n_session.terminal.running()
 def build_assistant(self):
  from assistant_ui import build_assistant
  self.addpage(build_assistant(self),True)
 def pin_desktop(self):
  if platform.system()!='Linux':QMessageBox.information(self,'Linux shortcut','Desktop pinning is available in the Linux app.');return
  import importlib.util
  try:
   spec=importlib.util.spec_from_file_location('desktop_setup',ROOT/'install-desktop.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);paths=module.install(ROOT,True);QMessageBox.information(self,'Shortcut added','Desktop shortcut created. Your desktop may ask you to Allow Launching.\n'+str(paths[-1]))
  except Exception as exc:QMessageBox.warning(self,'Could not create shortcut',str(exc))
 def check_updates(self):
  from updater import latest
  self.job('Check for updates',lambda r:latest(),self.update_found)
 def update_found(self,data):
  self.update_release=data;self.update_note.setText('Update '+data['version']+' available.' if data['available'] else 'You are up to date.');self.update_download.setEnabled(data['available'])
 def download_update(self):
  from updater import stage
  self.job('Download update',lambda r:stage(self.update_release),lambda message:self.update_note.setText(message))
 def build_setup(self):
  w,v=page();c,l=card();l.addWidget(label('Desktop / home screen','CardTitle'));l.addWidget(label('Create an application-menu entry and a desktop shortcut.'));l.addWidget(button('Pin app to desktop',self.pin_desktop,True));v.addWidget(c);c,l=card();l.addWidget(label('Updates','CardTitle'));self.update_note=label('Get updates from GitHub. Your saved data and engine files are preserved.');l.addWidget(self.update_note);line=QHBoxLayout();line.addWidget(button('Check for updates',self.check_updates));self.update_download=button('Download update',self.download_update);self.update_download.setEnabled(False);line.addWidget(self.update_download);line.addStretch();l.addLayout(line);v.addWidget(c);c,l=card();l.addWidget(label('Linux device services','CardTitle'));l.addWidget(label('Install your distribution’s libimobiledevice utilities, ideviceinstaller and libirecovery packages. usbmuxd must be available; unlock the device and approve Trust when pairing. Optional ffmpeg enables local ringtone creation. Files & Photos requires ifuse plus fusermount3 or fusermount; run bash install-device-services.sh once if these are missing. The GUI never installs system packages automatically.'));l.addWidget(label('Typical Debian/Ubuntu packages: libimobiledevice-utils usbmuxd ideviceinstaller libirecovery-utils ifuse ffmpeg. Package availability/names can vary by distribution.'));l.addWidget(label('The bundled original engine’s native Linux tools are used when available. The supplied archive initially contains download markers; its own setup may be required before all backends appear.'));v.addWidget(c);c,l=card();l.addWidget(label('Original legacy workflows','CardTitle'));l.addWidget(label('For advanced original restore, downgrade, jailbreak, ramdisk and blob methods, the upstream engine remains available in a separate advanced window. It is not the main interface and is not advertised as a completed graphical rewrite.'));l.addWidget(button('Open advanced engine window',self.open_legacy));v.addWidget(c);c,l=card();l.addWidget(label('Credits','CardTitle'));l.addWidget(label('Three.js authors · MIT · github.com/mrdoob/three.js\nSimple Icons contributors · CC0 · simpleicons.org\nLegacy iOS Kit · LukeZGD and contributors · GPL-3.0\nQt for Python / pyte / Ubuntu fonts retain their licenses.'));l.addWidget(label('The 3D rendering code uses Three.js. No 3uTools source, marketplace or proprietary device verification is included.'));v.addWidget(c);v.addStretch();self.addpage(w,True)
 def open_legacy(self):
  if self.busy or self.checkra1n_running():QMessageBox.information(self,'Operation active','Wait for the current operation to finish.');return
  if self.legacy is None:
   self.legacy=LegacyWindow();original=self.legacy.launch
   def guarded(wf):
    if self.busy or self.checkra1n_running():QMessageBox.information(self,'Operation active','Wait for the device-service operation to finish.');return
    original(wf)
   self.legacy.launch=guarded
  self.legacy.show();self.legacy.raise_();self.legacy.activateWindow()
 def export_report(self,key):
  data=self.reports.get(key) if key else self.reports
  if not data:QMessageBox.information(self,'No report','Run a report first.');return
  path,_=QFileDialog.getSaveFileName(self,'Export local report','device-report.json','JSON (*.json)')
  if path:
   try:Path(path).write_text(json.dumps({'report_kind':'Device service data — not a 3uTools verification report','data':data},indent=2,default=str),encoding='utf-8')
   except OSError as e:QMessageBox.warning(self,'Export failed',str(e))
 def closeEvent(self,event):
  if self.media_session is not None:event.ignore();QMessageBox.information(self,'Media connected','Disconnect media in Files & Photos before closing.');self.navigate(self.names.index('Files & Photos'));return
  if self.busy or self.checkra1n_running() or (self.legacy and self.legacy.terminal.running()):event.ignore();QMessageBox.warning(self,'Operation active','Finish the active operation before closing.');return
  if self.legacy:self.legacy.close()
  self.usb_timer.stop();super().closeEvent(event)
