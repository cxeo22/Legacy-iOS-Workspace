"""A graphical review/approve/run flow for bounded assistant actions."""
import threading
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit,QComboBox,QPlainTextEdit,QHBoxLayout,QMessageBox,QFileDialog
from main import page,card,label,button
from assistant_backend import ACTIONS,Plan,generate,local_plan,execute

def build_assistant(owner):
 from manager import table,rows
 w,v=page();v.addWidget(label('Tell it what you need. Review the steps. Then run.','Subtitle'))
 c,l=card();l.addWidget(label('Your request','CardTitle'));topic=QComboBox();topic.addItems(['Check my iPhone','Fix Trust connection','Download latest app update','Back up my iPhone','Capture screenshot','Prepare checkra1n','Custom request with AI']);l.addWidget(topic)
 prompt=QPlainTextEdit();prompt.setPlaceholderText('For example: check the battery and storage, then restart my iPhone.');prompt.setMaximumHeight(100);l.addWidget(prompt)
 l.addWidget(label('Gemini is configured by the app publisher. Making a custom action list reads a phone summary and sends its model, iOS, battery and storage with your request to Google. Serial numbers, UDID, names and wireless addresses are excluded. Review the list before anything is changed.'))
 controls=QHBoxLayout();create=button('Make action list',lambda:make(),True);controls.addWidget(create);controls.addStretch();l.addLayout(controls);v.addWidget(c)
 c,l=card();l.addWidget(label('Review before running','CardTitle'));note=label('No plan yet. Nothing has been run.');l.addWidget(note);steps=table(['Action','What it will do','Effect','Status']);steps.setMinimumHeight(240);l.addWidget(steps)
 line=QHBoxLayout();run=button('Run approved plan',lambda:approve(),True);run.setEnabled(False);stop=button('Stop after current step',lambda:cancel.set());stop.setEnabled(False);line.addWidget(run);line.addWidget(stop);line.addStretch();l.addLayout(line);v.addWidget(c)
 output=QPlainTextEdit();output.setReadOnly(True);output.setMaximumHeight(180);output.setPlaceholderText('Local results appear here.');v.addWidget(output);v.addStretch()
 state={'plan':None,'running':False,'revision':0};cancel=threading.Event()
 def invalidate(*args):
  state['revision']+=1;state['plan']=None;run.setEnabled(False)
  if not state['running']:note.setText('Request or device changed. Make a new action list.');rows(steps,[])
 def received(plan,revision):
  if revision!=state['revision']:return
  bindings=[]
  for action in plan.actions:
   if action in ('backup','crash_reports'):path=QFileDialog.getExistingDirectory(owner,'Choose where to create a new backup')
   elif action=='screenshot':path,_=QFileDialog.getSaveFileName(owner,'Save a new device screenshot','iphone-screenshot.png','PNG image (*.png)')
   elif action=='install_ipa':path,_=QFileDialog.getOpenFileName(owner,'Choose signed IPA to install','','IPA (*.ipa)')
   else:continue
   if not path:note.setText('File selection canceled. Nothing will run.');return
   bindings.append((action,path))
  plan=Plan(plan.actions,plan.target,tuple(bindings))
  state['plan']=plan;rows(steps,[(ACTIONS[a][0],ACTIONS[a][1]+(' · '+dict(plan.bindings)[a] if a in dict(plan.bindings) else ''),ACTIONS[a][2],'Waiting for approval') for a in plan.actions]);steps.resizeRowsToContents();run.setEnabled(True)
  note.setText('Target: '+(plan.target or 'This computer only')+' · Review every step below. No steps have run.')
 def make():
  if owner.busy:return
  invalidate();revision=state['revision'];target=owner.device_picker.currentData() or ''
  try:
   if topic.currentIndex()!=6:received(local_plan(topic.currentText(),target),revision)
   else:
    request=prompt.toPlainText()
    def plan_task(r):
     from assistant_backend import load_key,phone_context
     secret=load_key();info={};battery={};storage={}
     if target:
      info=r.info(target)
      try:battery=r.battery(target)
      except Exception:pass
      try:storage=r.storage(target)
      except Exception:pass
     return generate(request,secret,target=target,context=phone_context(info,battery,storage))
    owner.job('Read phone summary and make AI action list',plan_task,lambda p:received(p,revision))
  except Exception as exc:QMessageBox.warning(owner,'Action list',str(exc))
 def approve():
  if owner.busy or not state['plan']:return
  plan=state['plan']
  if plan.target and plan.target!=(owner.device_picker.currentData() or ''):invalidate();return
  details='\n\n'.join(plan.lines())+'\n\nTarget: '+(plan.target or 'This computer')+'\n\nRun exactly these steps?'
  if QMessageBox.question(owner,'Approve action list',details,QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
  state['plan']=None;run.setEnabled(False);cancel.clear();state['running']=True;stop.setEnabled(True);output.clear()
  def task(r):
   try:
    return execute(plan,r,approved=True,cancel=cancel,emit=lambda i,status:r.emit('__assistant__'+str(i)+'|'+status))
   finally:r.emit('__assistant_finished__')
  owner.job('Run approved assistant plan',task,finished,progress=progress)
  if not owner.worker:state['running']=False;stop.setEnabled(False)
 def progress(message):
  from PySide6.QtWidgets import QTableWidgetItem
  if message=='__assistant_finished__':
   state['running']=False;stop.setEnabled(False);note.setText('Finished or stopped. Make a new plan to run more actions.')
   for row in range(steps.rowCount()):
    if steps.item(row,3).text()=='Waiting for approval':steps.setItem(row,3,QTableWidgetItem('Skipped'))
   return
  if message.startswith('__assistant__'):
   i,status=message[len('__assistant__'):].split('|',1);steps.setItem(int(i),3,QTableWidgetItem(status))
 def finished(data):
  import json
  output.setPlainText(json.dumps(data,indent=2,default=str));owner.reports['Assistant results']=data
  if 'checkra1n_open' in data:owner.navigate(owner.names.index('checkra1n'))
  if 'media_open' in data:owner.navigate(owner.names.index('Files & Photos'))
  if 'ipsw_open' in data:owner.navigate(owner.names.index('Firmware'))
 def show_ai_fields(*args):prompt.setVisible(topic.currentIndex()==6)
 topic.currentIndexChanged.connect(show_ai_fields);show_ai_fields()
 topic.currentIndexChanged.connect(invalidate);prompt.textChanged.connect(invalidate);owner.device_picker.currentIndexChanged.connect(invalidate)
 owner.assistant_state=state;owner.assistant_run=run;owner.assistant_create=create;owner.assistant_steps=steps;owner.assistant_cancel=cancel
 return w
