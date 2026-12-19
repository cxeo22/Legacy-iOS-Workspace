"""Native multi-version IPSW selection and download queue."""
import json,threading
from pathlib import Path
from PySide6.QtCore import Qt,QStandardPaths
from PySide6.QtWidgets import QComboBox,QLineEdit,QHBoxLayout,QCheckBox,QFileDialog,QTableWidgetItem,QMessageBox
from main import card,label,button
from ipsw_backend import devices,firmwares,batch

def build(owner):
 from manager import table
 c,l=card();l.addWidget(label('Download multiple iOS versions','CardTitle'));line=QHBoxLayout();product=QComboBox();product.setEditable(True);product.setMinimumWidth(250);product.addItem('iPhone10,6');load_devices=button('Browse devices',lambda:models());use=button('Use connected device',lambda:connected());versions=button('Load versions',lambda:load(),True)
 for widget in (product,load_devices,use,versions):line.addWidget(widget)
 l.addLayout(line);signed=QCheckBox('Show signed versions only');l.addWidget(signed);records=table(['Select','iOS','Build','Size','Signing','Status']);records.setMinimumHeight(250);l.addWidget(records)
 downloads=QStandardPaths.writableLocation(QStandardPaths.DownloadLocation) or str(Path.home()/'Downloads');destination=QLineEdit(downloads);destination.setReadOnly(True);row=QHBoxLayout();row.addWidget(destination,1);choose=button('Choose folder',lambda:choose_folder());quick=button('Downloads',lambda:destination.setText(downloads));row.addWidget(choose);row.addWidget(quick);l.addLayout(row)
 actions=QHBoxLayout();select=button('Select all shown',lambda:select_all(True));clear=button('Clear selection',lambda:select_all(False));start=button('Download selected',lambda:download(),True);cancel_event=threading.Event();stop=button('Stop downloads',lambda:cancel_event.set());stop.setEnabled(False)
 for widget in (select,clear,start,stop):actions.addWidget(widget)
 l.addLayout(actions);note=label('Choose a device and load versions. Catalog: IPSW.me; downloads: Apple servers. Signing status can change. Downloading an unsigned IPSW does not make it restorable.');l.addWidget(note);l.addWidget(label('IPSW.me catalog · Apple-hosted downloads · Signing status changes; unsigned firmware may not be restorable.'));state={'items':[],'shown':[],'revision':0}
 def product_value():return product.currentData() if product.currentData() and product.currentText()==product.itemText(product.currentIndex()) else product.currentText().strip()
 def models():
  def got(items):
   product.clear()
   for identifier,name in items:product.addItem(name+' · '+identifier,identifier)
   note.setText('Choose an iPhone/iPad/iPod, then load its versions.')
  owner.job('Load device catalog',lambda r:devices(),got)
 def connected():
  value=owner.device_info.get('ProductType')
  if value:product.setEditText(value)
  else:QMessageBox.information(owner,'Read device first','Refresh your connected device on Home first, or enter its product ID.')
 def show():
  state['shown']=[item for item in state['items'] if not signed.isChecked() or item.signed];records.setRowCount(len(state['shown']))
  for i,item in enumerate(state['shown']):
   check=QTableWidgetItem();check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable);check.setCheckState(Qt.Unchecked);records.setItem(i,0,check)
   for j,text in enumerate([item.version,item.build,f'{item.size/1024**3:.2f} GiB','Signed' if item.signed else 'Unsigned','Ready'],1):records.setItem(i,j,QTableWidgetItem(text))
 def invalidate(*args):
  state['revision']+=1;state['items']=[];state['shown']=[];records.setRowCount(0);note.setText('Device changed. Load versions for the selected product.')
 def load():
  value=product_value();revision=state['revision']
  def got(data):
   if revision!=state['revision']:return
   state['items']=data['Records'];show();note.setText(data['Name']+' · '+str(len(state['items']))+' downloadable records · '+str(data['Skipped'])+' unsupported catalog entries omitted.')
  owner.job('Load iOS versions',lambda r:firmwares(value),got)
 def select_all(value):
  for i in range(records.rowCount()):records.item(i,0).setCheckState(Qt.Checked if value else Qt.Unchecked)
 def choose_folder():
  folder=QFileDialog.getExistingDirectory(owner,'Save IPSWs to',destination.text())
  if folder:destination.setText(folder)
 def set_busy(value):
  for widget in (product,load_devices,use,versions,signed,records,choose,quick,select,clear,start):widget.setEnabled(not value)
  stop.setEnabled(value)
 def progress(message):
  if not message.startswith('__ipsw__'):return
  name,status,current,total=json.loads(message[len('__ipsw__'):])
  for i,item in enumerate(state['shown']):
   if item.filename==name:records.setItem(i,5,QTableWidgetItem(status+(f' · {current/total*100:.0f}%' if status=='Downloading' else '')));break
 def download():
  if owner.busy:return
  items=tuple(item for i,item in enumerate(state['shown']) if records.item(i,0).checkState()==Qt.Checked)
  if not items:QMessageBox.information(owner,'Select IPSWs','Tick one or more iOS versions first.');return
  folder=destination.text()
  try:Path(folder).mkdir(parents=True,exist_ok=True)
  except OSError as exc:QMessageBox.warning(owner,'Destination unavailable',str(exc));return
  if QMessageBox.question(owner,'Download queue',f'Download {len(items)} IPSWs ({sum(item.size for item in items)/1024**3:.2f} GiB) to:\n{folder}\n\nExisting files will be preserved. Continue?',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
  cancel_event.clear();set_busy(True)
  def finished(data):note.setText(('Stopped. ' if data['Canceled'] else 'Queue finished. ')+str(len(data['Files']))+' files processed. See per-file status above.')
  owner.job('Download selected IPSWs',lambda r:batch(items,folder,cancel_event,lambda *data:r.emit('__ipsw__'+json.dumps(data))),finished,progress)
  if owner.worker:owner.worker.signals.done.connect(lambda:set_busy(False))
  else:set_busy(False)
 product.currentTextChanged.connect(invalidate);signed.toggled.connect(show);owner.ipsw_table=records;return c
