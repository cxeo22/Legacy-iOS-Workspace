import os,sys,unittest,tempfile,plistlib,zipfile
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'app'));os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from device_backend import Runner,BackendError,plist_output,battery_summary,firmware_info,firmware_match,flatten
U='a'*40
class BackendTests(unittest.TestCase):
 def test_device_selection_is_required_before_execution(self):
  r=Runner()
  with patch.object(r,'call') as call:
   with self.assertRaises(BackendError):r.info('')
   call.assert_not_called()
 def test_plist_xml_with_prefix_and_binary(self):
  value={'DeviceName':'Test device','ProductType':'iPhone5,1'}
  self.assertEqual(plist_output(b'notice\n'+plistlib.dumps(value)+b'\n'),value)
  self.assertEqual(plist_output(plistlib.dumps(value,fmt=plistlib.FMT_BINARY)),value)
  with self.assertRaises(BackendError):plist_output(b'Permission denied')
 def test_unsupported_battery_fields_stay_absent(self):
  self.assertEqual(battery_summary({}),{})
  out=battery_summary({'Battery':{'CycleCount':0,'DesignCapacity':1000,'NominalChargeCapacity':850}})
  self.assertEqual(out['Cycle count'],0);self.assertEqual(out['Calculated capacity ratio (%)'],85)
  self.assertNotIn('Charge (%)',out);self.assertNotIn('Calculated capacity ratio (%)',battery_summary({'DesignCapacity':0,'NominalChargeCapacity':850}))
 def test_battery_partial_service_failure_is_reported(self):
  r=Runner()
  with patch.object(r,'selected',side_effect=[plistlib.dumps({'BatteryCurrentCapacity':40}),BackendError('Unavailable')]):
   out=r.battery(U);self.assertEqual(out['Summary']['Charge (%)'],40);self.assertIn('Battery IORegistry',out['Unavailable sources'])
 def test_old_and_new_app_listing_arguments(self):
  for help_text,expected in [(b'--list-apps',['-l','-o','xml']),(b'COMMANDS: list --xml',['list','--xml'])]:
   r=Runner()
   with patch.object(r,'call',return_value=help_text),patch.object(r,'selected',return_value=plistlib.dumps([{'CFBundleIdentifier':'org.example.app'}])) as call:
    self.assertEqual(len(r.apps(U)),1);call.assert_called_once_with('ideviceinstaller',U,expected,60)
 def test_recovery_exit_targets_explicit_ecid(self):
  r=Runner()
  with patch.object(r,'call',return_value=b'ok') as call:
   r.exit_recovery('1234');call.assert_called_once_with('irecovery',['-i','0x4d2','-n'],60)
  for invalid in ('','abc','-1','18446744073709551616'):
   with self.assertRaises(BackendError):r.exit_recovery(invalid)
 def test_process_uses_argument_array_not_shell(self):
  r=Runner()
  with patch.object(r,'resolve',return_value='/usr/bin/ideviceinfo'),patch('device_backend.subprocess.run',return_value=Mock(returncode=0,stdout=b'ok',stderr=b'')) as run:
   r.call('ideviceinfo',['value with spaces; never shell'])
   self.assertFalse(run.call_args.kwargs['shell']);self.assertEqual(run.call_args.args[0],['/usr/bin/ideviceinfo','value with spaces; never shell'])
 def test_process_failure_does_not_become_success(self):
  r=Runner()
  with patch.object(r,'resolve',return_value='/usr/bin/ideviceinfo'),patch('device_backend.subprocess.run',return_value=Mock(returncode=1,stdout=b'',stderr=b'Trust denied')):
   with self.assertRaisesRegex(BackendError,'Trust denied'):r.call('ideviceinfo')
 def test_backend_names_cannot_escape_allowlist(self):
  with self.assertRaises(BackendError):Runner().resolve('../bash')
 def test_binary_firmware_manifest_and_model_check(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'example.ipsw'
   with zipfile.ZipFile(path,'w') as z:z.writestr('BuildManifest.plist',plistlib.dumps({'ProductVersion':'6.1.3','ProductBuildVersion':'10B329','SupportedProductTypes':['iPhone4,1']},fmt=plistlib.FMT_BINARY))
   info=firmware_info(path);self.assertEqual(info['iOS'],'6.1.3');self.assertIn('does not match',firmware_match(info,{'ProductType':'iPhone5,1'}));self.assertIn('NOT verified',firmware_match(info,{'ProductType':'iPhone4,1'}))
 def test_ring_export_preserves_existing_files(self):
  r=Runner()
  with tempfile.TemporaryDirectory() as folder:
   a=Path(folder)/'source.wav';a.write_bytes(b'fixture');b=Path(folder)/'out.m4r';b.write_bytes(b'keep')
   with patch.object(r,'call') as call:
    with self.assertRaises(BackendError):r.ringtone(a,b,0,30)
    call.assert_not_called();self.assertEqual(b.read_bytes(),b'keep')
 def test_ring_export_has_explicit_duration_and_format(self):
  r=Runner()
  with tempfile.TemporaryDirectory() as folder:
   a=Path(folder)/'source.wav';a.write_bytes(b'fixture');b=Path(folder)/'out.m4r'
   with patch.object(r,'call',return_value=b'') as call:
    r.ringtone(a,b,1,20);args=call.call_args.args[1];self.assertIn('-n',args);self.assertEqual(args[args.index('-t')+1],'20.0');self.assertEqual(args[args.index('-f')+1],'ipod')

class ManagerTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from PySide6.QtWidgets import QApplication
  from PySide6.QtGui import QFontDatabase
  from main import STYLE
  cls.app=QApplication.instance() or QApplication([]);cls.app.setStyleSheet(STYLE)
  for p in (ROOT/'assets/fonts').glob('*.ttf'):QFontDatabase.addApplicationFont(str(p))
 def new(self):
  from manager import DeviceManager
  with patch('manager.platform.system',return_value='Windows'):return DeviceManager()
 def test_all_graphical_pages_construct_and_navigate(self):
  w=self.new()
  try:
   self.assertEqual(w.stack.count(),13);self.assertNotIn('Session',w.names)
   for i in range(13):w.nav[i].click();self.assertEqual(w.stack.currentIndex(),i)
  finally:w.close()
 def test_diagnostics_and_app_tables_render_structured_data(self):
  w=self.new()
  try:
   w.show_apps([{'CFBundleDisplayName':'Example','CFBundleShortVersionString':'1.0','CFBundleIdentifier':'org.example.app'}]);self.assertEqual(w.apps_table.item(0,0).text(),'Example');w.app_filter.setText('missing');self.assertEqual(w.apps_table.rowCount(),0)
   from manager import rows
   rows(w.battery_table,[('Cycle count',123)]);self.assertEqual(w.battery_table.item(0,1).text(),'123')
  finally:w.close()
 def test_no_device_operation_can_run_without_selection(self):
  w=self.new()
  try:
   with patch.object(w,'job') as job,patch('manager.QMessageBox.information'):
    w.target_job('test',lambda r,u:None);job.assert_not_called()
  finally:w.close()
 def test_selection_change_clears_previous_device_data(self):
  w=self.new()
  try:
   w.device_info={'SerialNumber':'fixture'};w.reports={'Battery report':{'private':'fixture'}};w.selected_changed();self.assertEqual(w.reports,{});self.assertEqual(w.device_info,{})
  finally:w.close()
 def test_busy_state_blocks_actions_before_confirmation(self):
  w=self.new()
  try:
   w.busy=True
   with patch('manager.QMessageBox.information'),patch('manager.QMessageBox.warning') as warning,patch.object(w,'job') as job:
    w.target_job('write',lambda r,u:None,warning='confirm');warning.assert_not_called();job.assert_not_called()
   w.busy=False
  finally:w.close()
 def test_capabilities_never_claim_proprietary_verification(self):
  from manager import CAPABILITIES
  row=next(row for row in CAPABILITIES if row[0].startswith('3uTools verification'))
  self.assertEqual(row[1],'Unavailable')

 def test_assistant_requires_review_and_approval(self):
  w=self.new()
  try:
   w.device_picker.addItem('Test device','a'*40);w.device_picker.setCurrentIndex(0);w.assistant_create.click()
   self.assertEqual(w.assistant_steps.rowCount(),5);self.assertTrue(w.assistant_run.isEnabled())
   from PySide6.QtWidgets import QMessageBox
   with patch('assistant_ui.QMessageBox.question',return_value=QMessageBox.No),patch.object(w,'job') as job:
    w.assistant_run.click();job.assert_not_called()
   w.device_picker.clear();self.assertFalse(w.assistant_run.isEnabled());self.assertIsNone(w.assistant_state['plan'])
  finally:w.close()

 def test_firmware_catalog_can_select_multiple_versions_without_downloading(self):
  from ipsw_backend import Firmware
  from PySide6.QtWidgets import QPushButton
  from PySide6.QtCore import Qt
  w=self.new()
  try:
   item=Firmware('iPhone10,6','16.7','20H',10,False,'https://appldnld.apple.com/fixture.ipsw','sha256','0'*64)
   with patch('ipsw_ui.firmwares',return_value={'Name':'Fixture','Records':[item,item],'Skipped':0}),patch.object(w,'job',side_effect=lambda name,fn,callback=None,*args:callback(fn(Mock()))):
    next(b for b in w.findChildren(QPushButton) if b.text()=='Load versions').click()
   self.assertEqual(w.ipsw_table.rowCount(),2)
   next(b for b in w.findChildren(QPushButton) if b.text()=='Select all shown').click()
   self.assertEqual(w.ipsw_table.item(0,0).checkState(),Qt.Checked);self.assertEqual(w.ipsw_table.item(1,0).checkState(),Qt.Checked)
   with patch('ipsw_ui.QMessageBox.question',return_value=__import__('PySide6.QtWidgets',fromlist=['QMessageBox']).QMessageBox.No),patch.object(w,'job') as job:
    next(b for b in w.findChildren(QPushButton) if b.text()=='Download selected').click();job.assert_not_called()
   from PySide6.QtWidgets import QComboBox
   product=next(combo for combo in w.findChildren(QComboBox) if combo.isEditable());product.setEditText('iPad13,1');self.assertEqual(w.ipsw_table.rowCount(),0)
  finally:w.close()
 def test_observed_usb_mode_and_tablet_profile(self):
  w=self.new()
  try:
   with patch('checkra1n_backend.usb_modes',return_value={'USB mode':'DFU','Apple USB device count':1}):w.update_usb_mode()
   self.assertEqual(w.usb_badge.text(),'DFU mode');w.device_art.set_device('iPad13,1');self.assertEqual(w.device_art.profile['family'],'iPad')
  finally:w.close()

if __name__=='__main__':unittest.main()
