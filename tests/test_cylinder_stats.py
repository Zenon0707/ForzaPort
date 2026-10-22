import sqlite3,unittest
from vehicle_stats import adapt
class CylinderStatsTests(unittest.TestCase):
 def test_missing_source_count_never_leaks_foreign_id(self):
  s=sqlite3.connect(':memory:');t=sqlite3.connect(':memory:');self.addCleanup(s.close);self.addCleanup(t.close)
  for db in (s,t):db.executescript('CREATE TABLE Data_Car(Id INT,CylinderID INT);CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);')
  s.executescript('INSERT INTO Data_Car VALUES(1,99);INSERT INTO List_Cylinders VALUES(99,1,0);')
  t.executescript('INSERT INTO Data_Car VALUES(2,3);INSERT INTO List_Cylinders VALUES(3,6,0);')
  r=adapt(s,t,1,2)
  self.assertEqual(t.execute('SELECT CylinderID FROM Data_Car').fetchone()[0],3)
  self.assertEqual(r['cylinderPolicy']['status'],'NATIVE_CYLINDER_FALLBACK')
 def test_semantic_count_rebased_instead_of_numeric_id(self):
  s=sqlite3.connect(':memory:');t=sqlite3.connect(':memory:');self.addCleanup(s.close);self.addCleanup(t.close)
  for db in (s,t):db.executescript('CREATE TABLE Data_Car(Id INT,CylinderID INT);CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);')
  s.executescript('INSERT INTO Data_Car VALUES(1,99);INSERT INTO List_Cylinders VALUES(99,2,0);')
  t.executescript('INSERT INTO Data_Car VALUES(2,3);INSERT INTO List_Cylinders VALUES(3,6,0),(7,2,0);')
  adapt(s,t,1,2);self.assertEqual(t.execute('SELECT CylinderID FROM Data_Car').fetchone()[0],7)
