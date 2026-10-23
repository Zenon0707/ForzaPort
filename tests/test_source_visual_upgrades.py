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

 def test_complete_shared_and_empty_visual_choices(self):
  from source_visual_upgrades import stage
  def fixture(source):
   db=sqlite3.connect(':memory:');self.addCleanup(db.close)
   db.executescript('CREATE TABLE List_UpgradeCarBody(CarBodyID INT,Ordinal INT,IsStock INT);INSERT INTO List_UpgradeCarBody VALUES(10,1,1);CREATE TABLE List_UpgradeRearWing(Id INT,Ordinal INT,IsStock INT,Level INT,ManufacturerId INT,AeroPhysicsID INT);INSERT INTO List_UpgradeRearWing VALUES(1,1,1,0,1,1),(2,1,0,1,1,1),(3,1,0,3,1,1);CREATE TABLE List_AeroPhysics(AeroPhysicsID INT,Drag0 REAL);INSERT INTO List_AeroPhysics VALUES(1,.1);')
   if not source:db.execute('UPDATE List_UpgradeRearWing SET Ordinal=9');db.execute('UPDATE List_UpgradeCarBody SET Ordinal=9')
   return db
  inventory=dict(parts=[dict(type='RearWing',upgrades=[dict(Id=1,IsStock=True,models=[]),dict(Id=2,IsStock=False,models=[]),dict(Id=3,IsStock=False,models=[])],shared=[dict(Path='shared',UpgradeIds=[1,2])])])
  s,t=fixture(True),fixture(False);s.execute('UPDATE List_UpgradeRearWing SET ManufacturerId=999,Level=4 WHERE IsStock=0');r=stage(s,t,1,9,inventory,{'shared':'proof'})
  self.assertEqual(len(r['menuFallbacks']),2);self.assertEqual(r['selectionGeometryVersion'],2);self.assertEqual([len(b['models']) for b in r['bindings']],[1,0])
  with self.assertRaisesRegex(ValueError,'validated conversion'):stage(s,t,1,9,inventory,{})
