from pathlib import Path
p=Path('app/manager.py');s=p.read_text(encoding='utf-8')
s=s.replace("for widget in self.stat_values:widget.setText('—')","for widget in self.stat_values:widget.setText('—')\n  self.show_overview({})")
needle="v.addLayout(line);self.info_table=table(['Device field','Reported value']);"
replacement="""v.addLayout(line)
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
  v.addLayout(quick);v.addWidget(label('DEVICE DETAILS','Eyebrow'));self.info_table=table(['Device field','Reported value']);"""
assert needle in s;s=s.replace(needle,replacement)
s=s.replace('   self.show_device_fields()\n  self.target_job', '   self.show_device_fields();self.show_overview(data)\n  self.target_job')
pos=' def toggle_details(self):'
new=''' def show_overview(self,data):
  from dashboard import overview
  fields,charge,used=overview(data)
  for key,widget in self.overview_values.items():widget.setText(fields[key])
  for title,value in [('Battery',charge),('Storage & wireless',used)]:
   meter=self.overview_meters[title];meter.setVisible(value is not None)
   if value is not None:meter.setValue(round(value))
  errors=data.get('Unavailable',{})
  self.overview_note.setText(('Updated '+time.strftime('%H:%M:%S')+' · '+('Some services unavailable: '+', '.join(errors) if errors else 'Reported by your device.')) if data else 'Connect your device and press Refresh to load its information.')
'''
assert pos in s;s=s.replace(pos,new+pos);p.write_text(s,encoding='utf-8')
