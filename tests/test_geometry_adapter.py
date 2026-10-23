import sqlite3,unittest
from geometry_adapter import adapt,adapt_car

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
 def test_full_geometry_mass_is_independent_of_engine_and_gears(self):
  from test_combustion_stock import fixture
  with fixture(101) as s,fixture(202) as t:
   for c in [s,t]:c.executescript('CREATE TABLE List_UpgradeCarBodyWeight(Id INT,CarBodyId INT,IsStock INT,Mass REAL,InitialMass REAL,CMHeight REAL,CMBackFront REAL,CMLeftRight REAL);INSERT INTO List_UpgradeCarBodyWeight VALUES(1,1,1,1450,1450,.38,.39,.5);')
   t.execute('update Data_Car set NumGears=5,EngineConfigID=3,CurbWeight=20');t.execute('update List_UpgradeCarBodyWeight set Mass=2000')
   adapt_car(s,t,101,202)
   self.assertEqual(tuple(t.execute('select NumGears,EngineConfigID,CurbWeight from Data_Car').fetchone()),(5,3,14.5))
   self.assertEqual(t.execute('select Mass from List_UpgradeCarBodyWeight').fetchone()[0],1450)

if __name__=='__main__':unittest.main()

class DimensionTests(unittest.TestCase):
 def test_single_wheel_axle_supported_and_invalid_units_refused(self):
  from geometry_adapter import validate_body_dimensions
  body=dict(Wheelbase=1.27,ModelFrontTrackOuter=1.03,ModelRearTrackOuter=.146)
  validate_body_dimensions(body)
  for value in [0,-1,float('nan'),1030]:
   with self.assertRaises(ValueError):validate_body_dimensions(dict(body,ModelRearTrackOuter=value))
