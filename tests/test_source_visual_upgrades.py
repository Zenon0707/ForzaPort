import sqlite3,unittest
from source_visual_upgrades import audit

class SourceVisualAuditTests(unittest.TestCase):
 def db(self):
  c=sqlite3.connect(':memory:');self.addCleanup(c.close)
  c.executescript('CREATE TABLE List_UpgradeCarBody(CarBodyID INT,Ordinal INT,IsStock INT);INSERT INTO List_UpgradeCarBody VALUES(10,1,1);CREATE TABLE List_UpgradeRearWing(Id INT,Ordinal INT,IsStock INT);INSERT INTO List_UpgradeRearWing VALUES(1,1,1);CREATE TABLE List_AeroPhysics(AeroPhysicsID INT,Drag0 REAL);INSERT INTO List_AeroPhysics VALUES(1,0.1);');return c
 def report(self):return {'additions':[dict(table='List_UpgradeRearWing',row=dict(Id=2,Ordinal=1,IsStock=0))]}
 def test_exact_append_only(self):
  a,b=self.db(),self.db();b.execute('INSERT INTO List_UpgradeRearWing VALUES(2,1,0)');self.assertEqual(audit(a,b,self.report(),1)['addedRows'],1)
 def test_original_row_edit_rejected(self):
  a,b=self.db(),self.db();b.execute('INSERT INTO List_UpgradeRearWing VALUES(2,1,0)');b.execute('UPDATE List_AeroPhysics SET Drag0=8')
  with self.assertRaises(ValueError):audit(a,b,self.report(),1)
 def test_foreign_owner_rejected(self):
  a,b=self.db(),self.db();r=self.report();r['additions'][0]['row']['Ordinal']=2
  with self.assertRaises(ValueError):audit(a,b,r,1)
 def test_undeclared_append_rejected(self):
  a,b=self.db(),self.db();b.execute('INSERT INTO List_UpgradeRearWing VALUES(3,1,0)')
  with self.assertRaises(ValueError):audit(a,b,self.report(),1)
