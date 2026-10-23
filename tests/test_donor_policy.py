import sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from donor_selection import choose,score,archive_capabilities,controller_compatibility

class DonorTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close)
  self.db.executescript("""CREATE TABLE List_EngineConfig(ConfigID INT,EngineConfig TEXT);INSERT INTO List_EngineConfig VALUES(1,'I'),(2,'E');
  CREATE TABLE List_EnginePlacement(ID INT,EnginePlacement TEXT);INSERT INTO List_EnginePlacement VALUES(1,'Front'),(2,'Mid');
  CREATE TABLE List_DriveType(ID INT,DriveType TEXT);INSERT INTO List_DriveType VALUES(1,'AWD'),(2,'RWD');
  CREATE TABLE Data_Car(Id INT,MediaName TEXT,EngineConfigID INT,CurbWeight REAL,DriveTypeID INT,EnginePlacementID INT,IsOpenWheel INT,IsOpenCockpit INT);
  CREATE TABLE Data_Engine(EngineID INT,ConfigID INT,CylinderID INT,AspirationID_Stock INT,VariableTimingID INT);
  CREATE TABLE List_UpgradeEngine(Ordinal INT,EngineID INT,IsStock INT);
  CREATE TABLE Data_CarBody(Id INT,Wheelbase REAL,Width REAL,Length REAL,Height REAL);
  CREATE TABLE List_UpgradeCarBody(Ordinal INT,CarBodyID INT,IsStock INT);""")
  for cid,media,config,base in [(1,'UNFAMILIAR',1,3.0),(2,'WRONG_BODY',1,2.0),(3,'RIGHT_BODY',1,3.0),(4,'ELECTRIC',2,3.0)]:
   self.db.execute('INSERT INTO Data_Car VALUES(?,?,?,1500,1,1,0,0)',(cid,media,config))
   self.db.execute('INSERT INTO Data_CarBody VALUES(?,?,2,4,1.4)',(cid,base));self.db.execute('INSERT INTO List_UpgradeCarBody VALUES(?,?,1)',(cid,cid))
   if config==1:
    self.db.execute('INSERT INTO Data_Engine VALUES(?,1,4,1,1)',(cid,));self.db.execute('INSERT INTO List_UpgradeEngine VALUES(?,?,1)',(cid,cid))
   with zipfile.ZipFile(self.root/(media+'.zip'),'w') as z:
    for n in ['scene.carbin','scene/native_skeleton.modelbin','scene/native_skeleton.gr2','scene/rim_wheelLF.modelbin','scene/steeringwheel_a.modelbin']:z.writestr(n,b'fixture')
  self.db.commit();self.db.row_factory=sqlite3.Row
 def select(self,car=1,override=None):
  row=dict(self.db.execute('SELECT * FROM Data_Car WHERE Id=?',(car,)).fetchone())
  return choose(self.db,self.db,row,self.root,self.root/(row['MediaName']+'.zip'),override)
 def test_unfamiliar_piston_count_uses_nearest_family_and_reports(self):
  self.db.executescript('CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);INSERT INTO List_Cylinders VALUES(4,4,0),(99,1,0);')
  self.db.execute('UPDATE Data_Engine SET CylinderID=99 WHERE EngineID=1')
  self.db.execute("UPDATE Data_Car SET MediaName='ABSENT' WHERE Id=1")
  row=dict(self.db.execute('SELECT * FROM Data_Car WHERE Id=1').fetchone())
  r=choose(self.db,self.db,row,self.root,self.root/'UNFAMILIAR.zip')
  self.assertEqual(r['engineApproximation']['sourceCylinders'],1)
  self.assertEqual(r['engineApproximation']['nativeCylinders'],4)
  self.assertEqual(r['id'],3)
 def test_rotor_count_is_not_piston_approximation(self):
  self.db.executescript('CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);INSERT INTO List_Cylinders VALUES(4,4,0),(99,2,1);')
  self.db.execute('UPDATE Data_Engine SET CylinderID=99 WHERE EngineID=1')
  with self.assertRaisesRegex(ValueError,'structurally compatible'):self.select(1,3)
 def test_dimensions_select_compatible_body_not_only_engine(self):
  self.db.execute("UPDATE Data_Car SET MediaName='ABSENT' WHERE Id=1");row=dict(self.db.execute('SELECT * FROM Data_Car WHERE Id=1').fetchone());r=choose(self.db,self.db,row,self.root,self.root/'UNFAMILIAR.zip')
  self.assertEqual(r['id'],3);self.assertIn('Wheelbase',r['scoreTerms'])
 def test_ev_does_not_require_combustion_engine_rows(self):self.assertEqual(self.select(4)['id'],4)
 def test_override_cannot_bypass_powertrain_constraints(self):
  with self.assertRaisesRegex(ValueError,'structurally compatible'):self.select(4,3)
 def test_missing_animation_bind_rejects_candidate(self):
  with zipfile.ZipFile(self.root/'RIGHT_BODY.zip','w') as z:
   for n in ['scene.carbin','a_skeleton.modelbin','rim_wheelLF.modelbin']:z.writestr(n,b'fixture')
  with self.assertRaises(ValueError):self.select(1,3)
 def test_stable_id_tiebreak_not_names(self):
  self.db.execute('UPDATE Data_CarBody SET Wheelbase=3');self.assertEqual(self.select()['id'],1)
 def test_nonfinite_metric_refused(self):
  with self.assertRaisesRegex(ValueError,'Invalid'):score({'Wheelbase':float('inf')},{'Wheelbase':3})
 def test_controller_mapping_requires_both_door_clips(self):
  source=dict(declaredControllers=['doorlf','tachometer'],projectorSides=['left','right'])
  native=dict(clips={'doorlf_open':'Animations/doorlf_open.gr2','tachometer':'Animations/tachometer.gr2'},projectorSides=['left'])
  r=controller_compatibility(source,native)
  self.assertEqual(r['unmappedControllers'],['doorlf']);self.assertEqual(r['missingProjectorSides'],['right']);self.assertIn('tachometer',r['mappedControllers'])
 def test_mojo_declared_controllers_are_read_without_claiming_animation(self):
  p=self.root/'SOURCE.zip'
  with zipfile.ZipFile(p,'w') as z:z.writestr('Scene/animations/Mojo/MojoConfig.xml','<Root><AutovistaEvents><AutovistaEvent Name="doorLF" /></AutovistaEvents><GaugeNormalisers><GaugeNormaliser Name="fuel" /></GaugeNormalisers></Root>')
  r=archive_capabilities(p);self.assertEqual(r['declaredControllers'],['doorlf','fuel']);self.assertEqual(r['clips'],{})
 def test_compatible_controllers_break_otherwise_equal_donor_tie(self):
  with zipfile.ZipFile(self.root/'UNFAMILIAR.zip','a') as z:z.writestr('Scene/animations/Mojo/MojoConfig.xml','<Root><AutovistaEvent Name="doorLF" /></Root>')
  with zipfile.ZipFile(self.root/'RIGHT_BODY.zip','a') as z:
   for n in ('doorLF_open','doorLF_close'):z.writestr('Animations/'+n+'.gr2',b'fixture')
  self.db.execute('UPDATE Data_CarBody SET Wheelbase=3 WHERE Id=2')
  self.db.execute("UPDATE Data_Car SET MediaName='ABSENT' WHERE Id=1")
  row=dict(self.db.execute('SELECT * FROM Data_Car WHERE Id=1').fetchone())
  r=choose(self.db,self.db,row,self.root,self.root/'UNFAMILIAR.zip')
  self.assertEqual(r['id'],3);self.assertEqual(r['controllerCompatibility']['unmappedControllers'],[])

 def test_layout_is_a_requirement_not_a_scoring_penalty(self):
  self.db.execute('UPDATE Data_Car SET EnginePlacementID=2 WHERE Id=3')
  with self.assertRaisesRegex(ValueError,'foundation mismatch'):self.select(1,3)
  self.db.execute('UPDATE Data_Car SET EnginePlacementID=1,DriveTypeID=2 WHERE Id=3')
  with self.assertRaisesRegex(ValueError,'foundation mismatch'):self.select(1,3)
