"""Native media table. Device files are read-only and never sent to AI."""
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout,QFileDialog,QMessageBox,QComboBox,QLineEdit
from main import page,card,label,button
from media_backend import Media

def build(owner):
 from manager import table,rows
 w,v=page();owner.media_session=None;state={'relative':'','items':[]};v.addWidget(label('Browse the iPhone media service and copy files to your computer. The device is mounted read-only.','Subtitle'))
 c,l=card();mode=QComboBox();mode.addItems(['Media & photos','App Documents']);app_id=QLineEdit();app_id.setPlaceholderText('App bundle ID · or select an app in Apps and choose Browse documents');app_id.hide();mode.currentIndexChanged.connect(lambda index:app_id.setVisible(index==1));l.addWidget(mode);l.addWidget(app_id);owner.media_mode=mode;owner.media_app_id=app_id;note=label('Connect a device, then open its media.');l.addWidget(note);bar=QHBoxLayout()
 def reset():state.update(relative='',items=[]);rows(items,[]);note.setText('Device changed. Disconnect the previous media session before reconnecting.');path.setText('/')
 def current():
  session=owner.media_session
  if session is None:raise ValueError('Connect media first.')
  if session.target!=(owner.device_picker.currentData() or ''):raise ValueError('Disconnect the previous media session, then connect the selected device.')
  return session
 def display(data):
  state['items']=data;rows(items,[(x['name'],'Folder' if x['folder'] else 'File','—' if x['size'] is None else f"{x['size']/1024:.1f} KiB") for x in data]);path.setText('/'+state['relative']);note.setText('Read-only media · '+current().target[-6:]+' · '+str(len(data))+' items')
 def browse(relative):
  try:session=current()
  except Exception as exc:QMessageBox.information(owner,'Media',str(exc));return
  def loaded(data):state['relative']=relative;display(data)
  owner.job('Read media folder',lambda r:session.list(relative),loaded)
 def connect():
  if owner.media_session:QMessageBox.information(owner,'Media connected','Disconnect the current media session first.');return
  # Load the root in the same worker; callbacks must not start a second job.
  bundle=app_id.text().strip() if mode.currentIndex()==1 else ''
  if mode.currentIndex()==1 and not bundle:QMessageBox.information(owner,'Choose app','Enter the app bundle identifier or choose an installed app from Apps.');return
  def task(r,u):
   session=Media.connect(r,u,bundle)
   try:return session,session.list('')
   except Exception:session.disconnect(r);raise
  def got(result):owner.media_session=result[0];state['relative']='';display(result[1])
  owner.target_job('Connect read-only media',task,got)
 def disconnect():
  if owner.media_session is None:return
  session=owner.media_session
  def done(data):owner.media_session=None;reset();note.setText('Media disconnected.')
  owner.job('Disconnect media',lambda r:session.disconnect(r),done)
 def open_selected():
  i=items.currentRow()
  if i>=0 and state['items'][i]['folder']:browse(state['items'][i]['path'])
 def up():
  parent=Path(state['relative']).parent.as_posix();browse('' if parent=='.' else parent)
 def export():
  i=items.currentRow()
  if i<0:return
  try:session=current()
  except Exception as exc:QMessageBox.information(owner,'Media',str(exc));return
  item=state['items'][i]
  if item['folder']:
   destination=QFileDialog.getExistingDirectory(owner,'Choose parent folder for exported copy')
   if destination:destination=str(Path(destination)/item['name'])
  else:destination,_=QFileDialog.getSaveFileName(owner,'Export a new local copy',item['name'])
  if destination:owner.job('Export media copy',lambda r:session.export(item['path'],destination),lambda data:note.setText(data['Result']+' '+data['Exported to']))
 for title,callback in [('Connect media',connect),('Disconnect',disconnect),('Media root',lambda:browse('')),('Photos / DCIM',lambda:browse('DCIM')),('Up',up),('Export selected',export)]:bar.addWidget(button(title,callback))
 l.addLayout(bar);path=label('/','CardTitle');l.addWidget(path);v.addWidget(c);items=table(['Name','Type','Size']);items.doubleClicked.connect(lambda index:open_selected());v.addWidget(items,1);v.addWidget(label('AFC exposes media and file-sharing data, not every app’s private files or a complete music/photo-library sync service. Disconnect media before checkra1n.'));owner.device_picker.currentIndexChanged.connect(reset);owner.media_reset=reset;owner.media_table=items;return w
