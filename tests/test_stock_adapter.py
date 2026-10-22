import unittest
import test_electric_adapter as fixtures
from stock_adapter import adapt
class StockTests(fixtures.ElectricTests):
 def setUp(self):
  super().setUp()
  for c in [self.s,self.t]:c.executescript('CREATE TABLE List_UpgradeEngine(Ordinal INT,IsStock INT);CREATE TABLE Data_CarBody(Id INT,Wheelbase REAL,ModelWheelbase REAL,ModelFrontTrackOuter REAL,ModelRearTrackOuter REAL);INSERT INTO Data_CarBody VALUES(1,2.9,2.9,1.9,1.9);CREATE TABLE List_UpgradeCarBody(Id INT,Ordinal INT,IsStock INT,CarBodyID INT);INSERT INTO List_UpgradeCarBody VALUES(1,1,1,1);')
 def test_body_and_ev_gears_imported_on_own_rows(self):
  self.t.execute('update Data_CarBody set Wheelbase=2.5');r=adapt(self.s,self.t,1,1);self.assertEqual(self.t.execute('select Wheelbase from Data_CarBody').fetchone()[0],2.9);self.assertEqual(r['status'],'STAGED_SOURCE_STOCK_RUNTIME_UNVERIFIED')
 def test_shared_body_refused(self):
  self.t.execute('insert into List_UpgradeCarBody values(2,2,1,1)')
  with self.assertRaisesRegex(ValueError,'Shared target'):adapt(self.s,self.t,1,1)
 def test_unproven_units_refused(self):
  self.s.execute('update Data_CarBody set Wheelbase=2900')
  with self.assertRaisesRegex(ValueError,'units'):adapt(self.s,self.t,1,1)
if __name__=='__main__':unittest.main()
