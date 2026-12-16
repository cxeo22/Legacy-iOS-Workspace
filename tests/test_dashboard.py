import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'app'))
from dashboard import overview
class DashboardTests(unittest.TestCase):
 def test_reported_fields_and_storage(self):
  values,charge,used=overview({'Device':{'ProductType':'iPhone3,1','ActivationState':'Activated'},'Storage':{'TotalDataCapacity':100*1024**3,'TotalDataAvailable':25*1024**3},'Battery':{'Summary':{'Charge (%)':82,'Charging':False,'Cycle count':123}}})
  self.assertEqual(values['Product type'],'iPhone3,1');self.assertEqual(values['Used data'],'75.0 GiB');self.assertEqual(values['Charging'],'No');self.assertEqual(charge,82);self.assertEqual(used,75)
 def test_missing_and_invalid_values_are_not_zero_or_guessed(self):
  values,charge,used=overview({'Storage':{'TotalDataCapacity':1,'TotalDataAvailable':2},'Battery':{'Summary':{'Charge (%)':200}}})
  self.assertIsNone(charge);self.assertIsNone(used);self.assertEqual(values['Used data'],'Not reported');self.assertEqual(values['Hardware model'],'Not reported')
 def test_empty_and_zero_charge(self):
  values,charge,used=overview({});self.assertIsNone(charge);self.assertIsNone(used)
  self.assertEqual(overview({'Battery':{'Summary':{'Charge (%)':0}}})[1],0)
