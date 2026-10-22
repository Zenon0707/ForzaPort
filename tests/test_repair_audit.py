import sqlite3,unittest
from repair_audit import audit
class RepairTests(unittest.TestCase):
 def setUp(self):
  self.a=sqlite3.connect(':memory:');self.b=sqlite3.connect(':memory:');self.addCleanup(self.a.close);self.addCleanup(self.b.close)
  self.a.executescript("create table Data_Car(Id INT,MediaName TEXT,Displacement INT);insert into Data_Car values(1,'OWN',1998);create table List_UpgradeMotor(Id INT,Ordinal INT,IsStock INT,MotorID INT);insert into List_UpgradeMotor values(1,1,1,26);create table List_UpgradeMotorParts(Id INT,MotorID INT,TorqueScale REAL);insert into List_UpgradeMotorParts values(10,25,1);create table Combo_Colors(Id INT,Ordinal INT,Sequence INT);insert into Combo_Colors values(1,1,1);");self.a.commit();self.a.backup(self.b);self.b.execute('update List_UpgradeMotor set MotorID=25')
 def check(self):return audit(self.a,self.b,[1],{'car':1,'from':26,'to':25})
 def test_identity_recovery_allowed(self):self.assertEqual(self.check()['status'],'SCOPED_REPAIR_AUDIT_PASSED')
 def test_saved_component_change_refused(self):
  self.b.execute('update List_UpgradeMotorParts set Id=11')
  with self.assertRaisesRegex(ValueError,'Unrelated'):self.check()
 def test_car_identity_change_refused(self):
  self.b.execute("update Data_Car set MediaName='OTHER'")
  with self.assertRaisesRegex(ValueError,'scope'):self.check()
