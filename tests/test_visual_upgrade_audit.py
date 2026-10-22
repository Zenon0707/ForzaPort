import sqlite3,unittest
from visual_upgrade_audit import audit

class VisualAuditTests(unittest.TestCase):
 def db(self):
  c=sqlite3.connect(':memory:');self.addCleanup(c.close);c.executescript('CREATE TABLE List_UpgradeRearWing(Id INT,IsStock INT,Price INT,Ordinal INT);INSERT INTO List_UpgradeRearWing VALUES(1,1,0,1),(2,0,100,1);CREATE TABLE List_UpgradeCarBody(CarBodyID INT,Ordinal INT,IsStock INT);INSERT INTO List_UpgradeCarBody VALUES(10,1,1);CREATE TABLE Other(Id INT);INSERT INTO Other VALUES(1);');return c
 def choices(self):return [dict(table='List_UpgradeRearWing',targetPart=2,stock=False,action='withhold-unconverted-donor-choice')]
 def test_exact_nonstock_removal(self):
  a,b=self.db(),self.db();b.execute('DELETE FROM List_UpgradeRearWing WHERE Id=2');self.assertEqual(audit(a,b,self.choices(),1)['removedRows'],1)
 def test_unrelated_edit_refused(self):
  a,b=self.db(),self.db();b.execute('DELETE FROM List_UpgradeRearWing WHERE Id=2');b.execute('UPDATE Other SET Id=9')
  with self.assertRaises(ValueError):audit(a,b,self.choices(),1)
 def test_stock_removal_refused(self):
  a,b=self.db(),self.db();b.execute('DELETE FROM List_UpgradeRearWing WHERE Id=1');choices=self.choices();choices[0]['targetPart']=1
  with self.assertRaisesRegex(ValueError,'Stock'):audit(a,b,choices,1)
 def test_missing_removal_refused(self):
  with self.assertRaises(ValueError):audit(self.db(),self.db(),self.choices(),1)
