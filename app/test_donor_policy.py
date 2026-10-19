import sqlite3,unittest
from convert_car import choose_donor
class DonorTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close);self.c.executescript("create table List_EngineConfig(ConfigID integer,EngineConfig text);insert into List_EngineConfig values(6,'E'),(3,'I');create table Data_Car(Id integer,MediaName text,EngineConfigID integer);insert into Data_Car values(2101,'TES_ModelS_14',6),(2007,'TOY_GT86_13',3);")
 def test_ev_uses_tesla(self):self.assertEqual(choose_donor(self.c,self.c,{'EngineConfigID':6})['id'],2101)
 def test_combustion_uses_gt86(self):self.assertEqual(choose_donor(self.c,self.c,{'EngineConfigID':3})['id'],2007)
 def test_ev_rejects_combustion_override(self):
  with self.assertRaises(ValueError):choose_donor(self.c,self.c,{'EngineConfigID':6},2007)
if __name__=='__main__':unittest.main()
