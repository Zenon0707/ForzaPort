import sqlite3,unittest
from stock_adapter import adapt,choose_compatible_donor
from clutch_adapter import adapt as clutch
from stock_family import prepare

def fixture(cid):
 c=sqlite3.connect(':memory:');c.row_factory=sqlite3.Row
 c.executescript('''
 CREATE TABLE Data_Car(Id INT,MediaName TEXT,EngineConfigID INT,DriveTypeID INT,PowertrainID INT,CurbWeight REAL,WeightDistribution REAL,NumGears INT);
 CREATE TABLE Data_CarBody(Id INT,Wheelbase REAL,ModelFrontTrackOuter REAL,ModelRearTrackOuter REAL);
 INSERT INTO Data_CarBody VALUES(1,2.5,1.8,1.8);
 CREATE TABLE List_UpgradeCarBody(Id INT,Ordinal INT,CarBodyID INT,IsStock INT);
 CREATE TABLE Data_Engine(EngineID INT,ConfigID INT,CylinderID INT,AspirationID_Stock INT,VariableTimingID INT,MediaName TEXT,EngineName TEXT,Compression REAL);
 INSERT INTO Data_Engine VALUES(1,5,3,1,3,'POR_Native_12','3.8L F6',12);
 CREATE TABLE List_UpgradeEngine(Id INT,Ordinal INT,EngineID INT,Level INT,IsStock INT);
 CREATE TABLE List_UpgradeEngineCamshaft(Id INT,EngineID INT,IsStock INT,RedlineRPM REAL,TorqueCurveFullThrottleID INT);
 INSERT INTO List_UpgradeEngineCamshaft VALUES(1,1,1,8000,1);
 CREATE TABLE List_TorqueCurve(TorqueCurveID INT,Torque REAL);
 INSERT INTO List_TorqueCurve VALUES(1,350);
 CREATE TABLE List_UpgradeMotor(Id INT,Ordinal INT,IsStock INT,MotorID INT);
 CREATE TABLE List_UpgradeDrivetrain(Id INT,Ordinal INT,DrivetrainID INT,IsStock INT,PowertrainId INT);
 CREATE TABLE Data_Drivetrain(DrivetrainID INT,DrivetypeID INT,EngineMountingDirection INT,ShiftSystemID INT);
 INSERT INTO Data_Drivetrain VALUES(1,2,1,2);
 CREATE TABLE List_UpgradeDrivetrainTransmission(Id INT,DrivetrainID INT,IsStock INT,NumGears INT,GearRatio0 REAL,GearRatio1 REAL,GearRatio2 REAL,FinalDriveRatio REAL);
 INSERT INTO List_UpgradeDrivetrainTransmission VALUES(1,1,1,3,-3.9,3.9,2.05,4);
 CREATE TABLE Powertrains(Id INT,DrivetrainId INT,EnginePlacementId INT);
 INSERT INTO Powertrains VALUES(1,2,1);
 CREATE TABLE List_DriveType(ID INT,DriveType TEXT);
 INSERT INTO List_DriveType VALUES(2,'RWD');
 ''')
 c.execute('insert into Data_Car values(?,?,?,?,?,?,?,?)',(cid,'POR_Test_23',5,2,1,14.5,.39,2))
 c.execute('insert into List_UpgradeCarBody values(1,?,1,1)',(cid,))
 c.execute('insert into List_UpgradeEngine values(1,?,1,0,1)',(cid,))
 c.execute('insert into List_UpgradeDrivetrain values(1,?,1,1,1)',(cid,));c.commit();return c

class CombustionTests(unittest.TestCase):
 def setUp(self):
  self.s=fixture(101);self.t=fixture(202);self.addCleanup(self.s.close);self.addCleanup(self.t.close)
 def test_source_calibration_preserves_target_owner_and_native_curve(self):
  self.s.execute('update List_TorqueCurve set Torque=465');self.s.execute('update List_UpgradeEngineCamshaft set RedlineRPM=9000')
  adapt(self.s,self.t,101,202)
  self.assertEqual(self.t.execute('select Ordinal from List_UpgradeEngine').fetchone()[0],202)
  self.assertEqual(self.t.execute('select RedlineRPM from List_UpgradeEngineCamshaft').fetchone()[0],9000)
  self.assertEqual(self.t.execute('select Torque from List_TorqueCurve where TorqueCurveID=1').fetchone()[0],350)
  self.assertEqual(self.t.execute('select Torque from List_TorqueCurve where TorqueCurveID=2').fetchone()[0],465)
 def test_piston_approximation_preserves_native_identity_and_copies_stock_curve(self):
  for db in (self.s,self.t):db.executescript('CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);INSERT INTO List_Cylinders VALUES(3,6,0),(99,1,0);')
  self.s.execute('UPDATE Data_Engine SET CylinderID=99')
  self.s.execute('UPDATE List_TorqueCurve SET Torque=8')
  report=adapt(self.s,self.t,101,202)
  self.assertEqual(self.t.execute('SELECT CylinderID FROM Data_Engine').fetchone()[0],3)
  self.assertEqual(self.t.execute('SELECT Torque FROM List_TorqueCurve WHERE TorqueCurveID=2').fetchone()[0],8)
  self.assertTrue(any('engineApproximation' in x for x in report['changes']))
 def test_neutral_missing_stock_component_is_reported_without_fabrication(self):
  for db in (self.s,self.t):db.execute('CREATE TABLE List_UpgradeEnginePlaceholder(Id INT,EngineID INT,IsStock INT,MassDiff REAL,DragScale REAL)')
  self.s.execute('INSERT INTO List_UpgradeEnginePlaceholder VALUES(1,1,1,0,1)')
  report=adapt(self.s,self.t,101,202)
  self.assertTrue(any('neutral source stock placeholder' in x for x in report['unsupportedFields']))
  self.assertEqual(self.t.execute('SELECT count(*) FROM List_UpgradeEnginePlaceholder').fetchone()[0],0)
 def test_non_neutral_missing_stock_component_remains_blocked(self):
  for db in (self.s,self.t):db.execute('CREATE TABLE List_UpgradeEnginePlaceholder(Id INT,EngineID INT,IsStock INT,MassDiff REAL,DragScale REAL)')
  self.s.execute('INSERT INTO List_UpgradeEnginePlaceholder VALUES(1,1,1,8,1)')
  with self.assertRaisesRegex(NotImplementedError,'topology mismatch'):adapt(self.s,self.t,101,202)
 def test_donor_selection_requires_timing_match(self):
  self.t.execute('update Data_Engine set VariableTimingID=1')
  with self.assertRaises(NotImplementedError):choose_compatible_donor(self.s,self.t,dict(self.s.execute('select * from Data_Car').fetchone()))
 def test_clutch_timing_copies_without_changing_native_torque(self):
  for c in [self.s,self.t]:
   c.executescript('CREATE TABLE List_UpgradeDrivetrainClutch(Id INT,DrivetrainID INT,IsStock INT,ClutchInTime REAL,ClutchOutTime REAL,ClutchMaxTorque REAL);INSERT INTO List_UpgradeDrivetrainClutch VALUES(1,1,1,.1,.2,1200);')
  self.s.execute('update List_UpgradeDrivetrainClutch set ClutchInTime=.01,ClutchOutTime=.01,ClutchMaxTorque=500')
  clutch(self.s,self.t,1,1)
  self.assertEqual(tuple(self.t.execute('select ClutchInTime,ClutchOutTime,ClutchMaxTorque from List_UpgradeDrivetrainClutch').fetchone()),(.01,.01,1200))
 def test_family_transplant_does_not_modify_native_engine(self):
  self.t.execute('update Data_Engine set ConfigID=3,CylinderID=2')
  r=prepare(self.s,self.s,self.t,101,202)
  self.assertEqual(r['status'],'ISOLATED_NATIVE_ENGINE_FAMILY_CLONED')
  self.assertEqual(self.t.execute('select ConfigID from Data_Engine where EngineID=1').fetchone()[0],3)
  self.assertEqual(self.t.execute('select EngineID from List_UpgradeEngine where Ordinal=202').fetchone()[0],2)

if __name__=='__main__':unittest.main()


