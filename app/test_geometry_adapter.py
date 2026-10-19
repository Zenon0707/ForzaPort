import sqlite3,unittest
from geometry_adapter import adapt

class GeometryTests(unittest.TestCase):
 def setUp(self):
  self.s=sqlite3.connect(':memory:');self.t=sqlite3.connect(':memory:')
  for c in [self.s,self.t]:
   c.row_factory=sqlite3.Row;self.addCleanup(c.close)
   c.executescript('CREATE TABLE List_UpgradeCarBodyWeight(Id INT,CarBodyId INT,IsStock INT,Mass REAL,InitialMass REAL,CMHeight REAL,CMBackFront REAL,CMLeftRight REAL);INSERT INTO List_UpgradeCarBodyWeight VALUES(1,1,1,2000,2000,.5,.5,.5);INSERT INTO List_UpgradeCarBodyWeight VALUES(2,2,1,2000,2000,.5,.5,.5);CREATE TABLE CarTrackOffsets(Id INTEGER PRIMARY KEY,FrontOffset REAL,RearOffset REAL,UpgradeFrontOffset REAL,UpgradeRearOffset REAL);')
 def test_physics_weight_and_balance_are_copied_without_other_body(self):
  self.s.execute('update List_UpgradeCarBodyWeight set Mass=1450,InitialMass=1450,CMBackFront=.39 where Id=1')
  adapt(self.s,self.t,101,202,1,2)
  self.assertEqual(tuple(self.t.execute('select Mass,CMBackFront from List_UpgradeCarBodyWeight where Id=2').fetchone()),(1450,.39))
  self.assertEqual(self.t.execute('select Mass from List_UpgradeCarBodyWeight where Id=1').fetchone()[0],2000)
 def test_missing_source_offset_resets_only_target_override(self):
  self.t.executescript('INSERT INTO CarTrackOffsets VALUES(202,.02,.03,.04,.05);INSERT INTO CarTrackOffsets VALUES(999,.1,.1,.1,.1);')
  adapt(self.s,self.t,101,202,1,2)
  self.assertEqual(self.t.execute('select FrontOffset from CarTrackOffsets where Id=202').fetchone()[0],0)
  self.assertEqual(self.t.execute('select FrontOffset from CarTrackOffsets where Id=999').fetchone()[0],.1)
 def test_spacer_tiers_reported_without_inventing_native_upgrade(self):
  self.s.executescript('CREATE TABLE List_UpgradeCarBodyTrackSpacingFront(CarBodyId INT,Level INT,IsStock INT,Spacing REAL,Price INT);INSERT INTO List_UpgradeCarBodyTrackSpacingFront VALUES(1,1,0,.02,100);')
  r=adapt(self.s,self.t,101,202,1,2)
  self.assertEqual(r['spacers']['choices']['Front'][0]['Spacing'],.02)
  self.assertEqual(r['spacers']['status'],'REPORTED_NOT_SELECTABLE_IN_FH2')

if __name__=='__main__':unittest.main()
