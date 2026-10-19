import unittest
from test_combustion_stock import fixture
from stock_adapter import adapt
from stock_delta import audit

class DeltaTests(unittest.TestCase):
 def setUp(self):
  self.s=fixture(101);self.before=fixture(202);self.after=fixture(202)
  for c in [self.s,self.before,self.after]:self.addCleanup(c.close)
 def test_owned_calibration_preserves_unrelated_original_rows(self):
  adapt(self.s,self.after,101,202)
  self.assertEqual(audit(self.before,self.after,[202])['status'],'UNRELATED_ORIGINAL_ROWS_PRESERVED')
 def test_unrelated_car_change_rejected(self):
  for c in [self.before,self.after]:c.execute("insert into Data_Car select 999,'OTHER',EngineConfigID,DriveTypeID,PowertrainID,CurbWeight,WeightDistribution,NumGears from Data_Car where Id=202")
  self.after.execute('update Data_Car set CurbWeight=1 where Id=999')
  with self.assertRaisesRegex(ValueError,'Unrelated original'):audit(self.before,self.after,[202])
 def test_overwritten_owner_ordinal_rejected(self):
  self.after.execute('update List_UpgradeEngine set Ordinal=101')
  with self.assertRaisesRegex(ValueError,'identity lost'):audit(self.before,self.after,[202])

if __name__=='__main__':unittest.main()
