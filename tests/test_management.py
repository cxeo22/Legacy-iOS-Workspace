import sys,tempfile,unittest,plistlib
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
from media_backend import Media
from device_backend import Runner,BackendError
from backup_catalog import catalog
from checkra1n_backend import usb_modes,postflight
from assistant_backend import Plan,execute
U='a'*40
class ManagementTests(unittest.TestCase):
 def test_media_paths_cannot_escape_or_clobber_existing_files(self):
  with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as out:
   root=Path(root);(root/'photo.jpg').write_bytes(b'image');media=Media(root,U);dest=Path(out)/'existing.jpg';dest.write_bytes(b'keep')
   with self.assertRaises(BackendError):media.resolve('../outside')
   with self.assertRaises(BackendError):media.resolve(str(root/'photo.jpg'))
   with self.assertRaises(BackendError):media.export('photo.jpg',dest)
   self.assertEqual(dest.read_bytes(),b'keep')
   with self.assertRaises(BackendError):media.export('photo.jpg',root/'copy.jpg')
 def test_media_browses_and_exports_without_device_changes(self):
  with tempfile.TemporaryDirectory() as root,tempfile.TemporaryDirectory() as out:
   root=Path(root);(root/'DCIM').mkdir();(root/'DCIM/photo.jpg').write_bytes(b'image');media=Media(root,U)
   self.assertEqual(media.list()[0]['name'],'DCIM');self.assertTrue(media.list()[0]['folder']);dest=Path(out)/'export'
   media.export('DCIM',dest);self.assertEqual((dest/'photo.jpg').read_bytes(),b'image');self.assertEqual((root/'DCIM/photo.jpg').read_bytes(),b'image')
 def test_ifuse_uses_explicit_target_read_only_and_documents(self):
  import media_backend
  with tempfile.TemporaryDirectory() as folder,patch.object(media_backend,'MOUNTS',Path(folder)),patch('media_backend.platform.system',return_value='Linux'),patch('media_backend.os.path.ismount',return_value=True):
   runner=Mock();session=Media.connect(runner,U,'org.example.app');args=runner.call.call_args.args
   self.assertEqual(args[0],'ifuse');self.assertEqual(args[1][1:],['-u',U,'-o','ro','--documents','org.example.app']);self.assertEqual(session.target,U)
 def test_invalid_document_identifier_never_reaches_command(self):
  r=Mock()
  with self.assertRaises(BackendError):Media.connect(r,U,'org.example;rm -rf /')
  r.call.assert_not_called()
 def test_crash_export_keeps_device_originals_and_new_folder(self):
  with tempfile.TemporaryDirectory() as folder:
   runner=Runner()
   with patch.object(runner,'call',return_value=b'Copy: example.crash') as call:
    result=runner.crash_reports(U,folder)
   args=call.call_args.args;self.assertEqual(args[0],'idevicecrashreport');self.assertEqual(args[1][:3],['-u',U,'--keep']);self.assertTrue(Path(result['Folder']).is_relative_to(Path(folder).resolve()))
 def test_partial_services_preserve_errors(self):
  runner=Runner()
  with patch.object(runner,'selected',side_effect=[plistlib.dumps({'Charge':50}),BackendError('unavailable'),plistlib.dumps({'Version':'fixture'})]):result=runner.services(U)
  self.assertIn('Battery service',result['Services']);self.assertIn('Storage service',result['Unavailable'])
 def test_backup_catalog_handles_nested_layout_and_corrupt_metadata(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);device=root/'backup'/U;device.mkdir(parents=True);(device/'Info.plist').write_bytes(plistlib.dumps({'Device Name':'Fixture','Product Type':'iPhone9,1','Product Version':'14.5'}));(device/'Manifest.plist').write_bytes(plistlib.dumps({'IsEncrypted':True}));(device/'Status.plist').write_bytes(b'bad')
   records=catalog(root);self.assertEqual(len(records),1);self.assertEqual(records[0]['Device'],'Fixture');self.assertTrue(records[0]['Encrypted']);self.assertIn('unreadable',records[0]['Notes'])
 def test_usb_mode_detection_is_observed_not_guessed(self):
  with tempfile.TemporaryDirectory() as folder:
   device=Path(folder)/'1-1';device.mkdir();(device/'idVendor').write_text('05ac');(device/'idProduct').write_text('1227')
   with patch('checkra1n_backend.platform.system',return_value='Linux'):data=usb_modes(Path(folder))
   self.assertEqual(data['USB mode'],'DFU');self.assertEqual(data['Apple USB device count'],1)
 def test_postflight_does_not_claim_active_jailbreak(self):
  runner=Mock();runner.info.return_value={'ProductType':'iPhone9,1','ProductVersion':'14.5'};runner.apps.return_value=[{'CFBundleIdentifier':'com.saurik.Cydia'}]
  result=postflight(runner,U);self.assertEqual(result['Package-manager apps'],'Cydia');self.assertIn('do not prove',result['Interpretation'])
 def test_ai_crash_export_needs_explicit_path(self):
  r=Mock()
  with self.assertRaises(ValueError):execute(Plan(('crash_reports',),U),r,approved=True)
  r.crash_reports.assert_not_called()
 def test_ai_media_page_open_does_not_mount_or_export(self):
  r=Mock();result=execute(Plan(('media_open',)),r,approved=True);self.assertIn('media_open',result);self.assertEqual(r.mock_calls,[])
 def test_gemini_selects_available_lightweight_model_and_caches(self):
  import json,assistant_backend
  response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False);response.read.return_value=json.dumps({'models':[{'name':'models/gemini-flash-lite-latest','supportedGenerationMethods':['generateContent']}]}).encode();opener=Mock();opener.open.return_value=response
  with patch.dict(assistant_backend._MODEL_CACHE,{},clear=True),patch('assistant_backend.urllib.request.build_opener',return_value=opener):
   self.assertEqual(assistant_backend.choose_model('test-only-key'),'gemini-flash-lite-latest');self.assertEqual(assistant_backend.choose_model('test-only-key'),'gemini-flash-lite-latest');self.assertEqual(opener.open.call_count,1)
 def test_gemini_missing_supported_model_is_not_invented(self):
  import json,assistant_backend
  response=Mock();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False);response.read.return_value=json.dumps({'models':[]}).encode();opener=Mock();opener.open.return_value=response
  with patch.dict(assistant_backend._MODEL_CACHE,{},clear=True),patch('assistant_backend.urllib.request.build_opener',return_value=opener):
   with self.assertRaisesRegex(ValueError,'No configured'):assistant_backend.choose_model('test-only-key')
