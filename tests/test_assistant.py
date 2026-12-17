import json,os,sys,threading,unittest
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
from assistant_backend import Plan,parse_plan,execute,generate,local_plan
U='a'*40
class AssistantTests(unittest.TestCase):
 def test_rejects_model_commands_and_parameters(self):
  for raw in ['{"actions":["shell"]}','{"actions":["battery"],"command":"rm -rf /"}','{"actions":[{"action":"battery"}]}','{"actions":[]}','{"actions":["battery","battery"]}']:
   with self.assertRaises(ValueError):parse_plan(raw,U)
 def test_approval_required_and_no_device_without_target(self):
  runner=Mock()
  with self.assertRaises(ValueError):execute(Plan(('discover',)),runner)
  runner.discover.assert_not_called()
  with self.assertRaises(Exception):Plan(('restart_device',))
 def test_executes_exact_steps_and_target(self):
  runner=Mock();plan=Plan(('battery','storage'),U)
  result=execute(plan,runner,approved=True)
  runner.battery.assert_called_once_with(U);runner.storage.assert_called_once_with(U);runner.reboot.assert_not_called();self.assertEqual(list(result),['battery','storage'])
 def test_stops_on_failure(self):
  runner=Mock();runner.battery.side_effect=RuntimeError('USB disconnected')
  with self.assertRaises(RuntimeError):execute(Plan(('battery','restart_device'),U),runner,approved=True)
  runner.reboot.assert_not_called()
 def test_cancel_before_execution(self):
  runner=Mock();cancel=threading.Event();cancel.set()
  self.assertEqual(execute(Plan(('discover',)),runner,approved=True,cancel=cancel),{});runner.discover.assert_not_called()
 def test_custom_ai_sends_no_target_or_device_results(self):
  response=Mock();response.read.return_value=json.dumps({'candidates':[{'content':{'parts':[{'text':'{"actions":["battery"]}'}]}}]}).encode();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
  opener=Mock();opener.open.return_value=response
  with patch('assistant_backend.urllib.request.build_opener',return_value=opener):
   plan=generate('Check battery','fixture-key','model',U)
  req=opener.open.call_args.args[0];self.assertNotIn(U,req.data.decode());self.assertNotIn('fixture-key',req.data.decode());self.assertEqual(plan.actions,('battery',));self.assertTrue(req.full_url.startswith('https://generativelanguage.googleapis.com/'))
 def test_missing_key_has_useful_error(self):
  with patch('assistant_backend.load_key',side_effect=ValueError('Shared Gemini API key is not configured.')):
   with self.assertRaisesRegex(ValueError,'API key'):generate('test')
 def test_local_update_plan_needs_no_device(self):
  self.assertEqual(local_plan('Download latest app update').actions,('check_updates','download_update'))

 def test_gemini_uses_header_key_and_rejects_unsafe_response(self):
  response=Mock();response.read.return_value=json.dumps({'candidates':[{'content':{'parts':[{'text':'{"actions":["battery"]}'}]}}]}).encode();response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
  opener=Mock();opener.open.return_value=response
  with patch('assistant_backend.urllib.request.build_opener',return_value=opener):
   plan=generate('Check battery','fixture-key','gemini-model',U,'Gemini')
  req=opener.open.call_args.args[0]
  self.assertEqual(plan.actions,('battery',));self.assertTrue(req.full_url.endswith('/gemini-model:generateContent'));self.assertNotIn('fixture-key',req.full_url);self.assertNotIn(U,req.data.decode());self.assertEqual(req.get_header('X-goog-api-key'),'fixture-key')
  response.read.return_value=json.dumps({'candidates':[{'content':{'parts':[{'text':'{"actions":["shell"]}'}]}}]}).encode()
  with patch('assistant_backend.urllib.request.build_opener',return_value=opener):
   with self.assertRaises(ValueError):generate('test','fixture-key','gemini-model',U,'Gemini')

 def test_phone_summary_excludes_identifiers_and_invalid_values(self):
  from assistant_backend import phone_context
  data=phone_context({'ProductType':'iPhone3,1','UniqueDeviceID':U,'SerialNumber':'private','DeviceName':'private name','WiFiAddress':'private'}, {'Summary':{'Charge (%)':44,'Cycle count':123,'Reported data':{'secret':'private'}}}, {'TotalDataCapacity':100,'TotalDataAvailable':float('nan')})
  self.assertEqual(data['ProductType'],'iPhone3,1');self.assertEqual(data['Charge (%)'],44);self.assertNotIn('UniqueDeviceID',data);self.assertNotIn('SerialNumber',data);self.assertNotIn('TotalDataAvailable',data);self.assertNotIn('private',json.dumps(data))
 def test_backup_requires_reviewed_path_before_any_action(self):
  runner=Mock()
  with self.assertRaises(ValueError):execute(Plan(('battery','backup'),U),runner,approved=True)
  runner.battery.assert_not_called()
 def test_backup_uses_exact_user_selected_folder(self):
  import tempfile
  with tempfile.TemporaryDirectory() as folder:
   runner=Mock();plan=Plan(('backup',),U,(('backup',folder),));execute(plan,runner,approved=True);runner.backup.assert_called_once_with(U,folder);self.assertIn(folder,plan.lines()[0])
 def test_rejects_extra_file_selections_and_old_provider(self):
  with self.assertRaises(ValueError):Plan(('battery',),U,(('backup','/tmp'),))
  with self.assertRaisesRegex(ValueError,'Gemini only'):generate('test','fixture',provider='OpenAI')
