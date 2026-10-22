import unittest
from test_combustion_stock import fixture
from upgrade_adapter import adapt,audit

class UpgradeTests(unittest.TestCase):
 def setUp(self):
  self.s=fixture(101);self.t=fixture(202);self.b=fixture(202)
  for c in [self.s,self.t,self.b]:
   self.addCleanup(c.close);c.execute('alter table List_UpgradeEngineCamshaft add column Level INT default 0');c.execute('alter table List_UpgradeDrivetrainTransmission add column Level INT default 0');c.execute('create table List_UpgradeTireCompound(Id INT,Ordinal INT,Level INT,IsStock INT,TireCompoundID INT)')
 def test_component_curve_copied_without_changing_installed_identity(self):
  self.s.execute('update List_UpgradeEngineCamshaft set RedlineRPM=9000');r=adapt(self.s,self.t,101,202)
  self.assertEqual(tuple(self.t.execute('select Id,IsStock,RedlineRPM from List_UpgradeEngineCamshaft').fetchone()),(1,1,9000))
  self.assertEqual(self.t.execute('select count(*) from List_TorqueCurve').fetchone()[0],2)
  self.assertEqual(audit(self.b,self.t,[202])['status'],'UPGRADE_ISOLATION_PASSED')
 def test_cylinder_approximation_does_not_recalibrate_native_engine_tiers(self):
  for db in (self.s,self.t):db.executescript('CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);INSERT INTO List_Cylinders VALUES(3,6,0),(99,1,0);')
  self.s.execute('UPDATE Data_Engine SET CylinderID=99')
  self.s.execute('UPDATE List_UpgradeEngineCamshaft SET RedlineRPM=4000')
  report=adapt(self.s,self.t,101,202)
  self.assertEqual(self.t.execute('SELECT RedlineRPM FROM List_UpgradeEngineCamshaft').fetchone()[0],8000)
  self.assertTrue(any(x['table']=='List_UpgradeEngine*' for x in report['skipped']))
 def test_missing_tier_is_preserved_and_reported(self):
  self.t.execute('insert into List_UpgradeEngineCamshaft(Id,EngineID,IsStock,RedlineRPM,TorqueCurveFullThrottleID) values(2,1,0,10000,1)');r=adapt(self.s,self.t,101,202)
  self.assertTrue(any(x.get('targetPart')==2 for x in r['skipped']))
  self.assertEqual(self.t.execute('select RedlineRPM from List_UpgradeEngineCamshaft where Id=2').fetchone()[0],10000)
 def test_shared_family_is_refused(self):
  self.t.execute('insert into List_UpgradeEngine values(2,999,1,0,1)')
  with self.assertRaisesRegex(ValueError,'Shared target'):adapt(self.s,self.t,101,202)
 def test_nonfinite_dependency_refused(self):
  self.s.execute('update List_TorqueCurve set Torque=?',(float('inf'),))
  with self.assertRaisesRegex(ValueError,'Nonfinite'):adapt(self.s,self.t,101,202)
 def test_owner_reassignment_refused_by_audit(self):
  self.t.execute('update List_UpgradeEngineCamshaft set EngineID=999')
  with self.assertRaisesRegex(ValueError,'owner/selection'):audit(self.b,self.t,[202])

if __name__=='__main__':unittest.main()
