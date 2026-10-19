import sqlite3,unittest
from electric_adapter import adapt
class ElectricTests(unittest.TestCase):
 def setUp(self):
  self.s=sqlite3.connect(':memory:');self.t=sqlite3.connect(':memory:');self.addCleanup(self.s.close);self.addCleanup(self.t.close)
  for c in [self.s,self.t]:
   c.executescript('''CREATE TABLE Data_Car(Id INT,EngineConfigID INT,NumGears INT,DriveTypeID INT,PowertrainID INT,CurbWeight REAL,WeightDistribution REAL);
CREATE TABLE List_EngineConfig(ConfigID INT,EngineConfig TEXT);INSERT INTO List_EngineConfig VALUES(6,'E');INSERT INTO Data_Car VALUES(1,6,2,3,5,20,0.5);
CREATE TABLE List_UpgradeMotor(Id INT,Ordinal INT,IsStock INT,MotorID INT);INSERT INTO List_UpgradeMotor VALUES(10,1,1,7);
CREATE TABLE Data_Motor(MotorID INT,MediaName TEXT,TorqueCurveFullThrottleID INT,NumRPMEntriesArray INT,RedlineRPM REAL);INSERT INTO Data_Motor VALUES(7,'NATIVE',8,3,16000);
CREATE TABLE List_TorqueCurve(TorqueCurveID INT,NumTorqueValues INT,v0 REAL);INSERT INTO List_TorqueCurve VALUES(8,3,1);
CREATE TABLE List_UpgradeMotorParts(Id INT,MotorID INT,TorqueScale REAL);INSERT INTO List_UpgradeMotorParts VALUES(1,7,1);
CREATE TABLE List_UpgradeDrivetrain(Id INT,Ordinal INT,IsStock INT,DrivetrainID INT,PowertrainId INT);INSERT INTO List_UpgradeDrivetrain VALUES(10,1,1,20,5);
CREATE TABLE List_UpgradeDrivetrainTransmission(Id INT,DrivetrainID INT,IsStock INT,Level INT,NumGears INT,GearRatio0 REAL,GearRatio1 REAL,GearRatio2 REAL,FinalDriveRatio REAL);INSERT INTO List_UpgradeDrivetrainTransmission VALUES(30,20,1,0,3,-3.9,3.9,2.05,4);
CREATE TABLE Data_Drivetrain(DrivetrainID INT,DrivetypeID INT,EngineMountingDirection INT,ShiftSystemID INT);INSERT INTO Data_Drivetrain VALUES(20,3,0,5);
CREATE TABLE Powertrains(Id INT,DrivetrainId INT,EnginePlacementId INT);INSERT INTO Powertrains VALUES(5,3,2);
CREATE TABLE List_DriveType(ID INT,DriveType TEXT);INSERT INTO List_DriveType VALUES(3,'AWD');''')
 def test_isolated_motor_and_two_gears(self):
  r=adapt(self.s,self.t,1,1);self.assertEqual(r['forwardGears'],2);self.assertEqual(r['motorId'],7);self.assertEqual(self.t.execute('select count(*) from Data_Motor where MotorID=7').fetchone()[0],1);self.assertNotEqual(r['curveId'],8)
 def test_repeated_adaptation_keeps_saved_part_ids(self):
  before=self.t.execute('select Id,MotorID from List_UpgradeMotorParts').fetchall()
  adapt(self.s,self.t,1,1);adapt(self.s,self.t,1,1)
  self.assertEqual([tuple(r) for r in self.t.execute('select Id,MotorID from List_UpgradeMotorParts')],before)
 def test_shared_motor_refused(self):
  self.t.execute('insert into List_UpgradeMotor values(11,2,1,7)')
  with self.assertRaisesRegex(ValueError,'Shared target motor'):adapt(self.s,self.t,1,1)
 def test_combustion_refused(self):
  self.s.execute("update List_EngineConfig set EngineConfig='I'")
  with self.assertRaisesRegex(ValueError,'electric'):adapt(self.s,self.t,1,1)
 def test_reverse_count_mismatch_refused(self):
  self.s.execute('update List_UpgradeDrivetrainTransmission set NumGears=2')
  with self.assertRaisesRegex(ValueError,'gear-count'):adapt(self.s,self.t,1,1)
 def test_shared_drivetrain_refused(self):
  self.t.execute('insert into List_UpgradeDrivetrain values(11,2,1,20,5)')
  with self.assertRaisesRegex(ValueError,'Shared target'):adapt(self.s,self.t,1,1)
if __name__=='__main__':unittest.main()
