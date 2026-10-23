import copy,json,sqlite3,struct,tempfile,unittest
from pathlib import Path
from experimental_steering import add_drift,contract,encode,publish,rebind,validate,sidecar,NAME
from test_combustion_stock import fixture
from upgrade_adapter import adapt

class SteeringTests(unittest.TestCase):
 def setUp(self):
  self.s=fixture(101);self.t=fixture(202)
  for c in (self.s,self.t):
   self.addCleanup(c.close);c.row_factory=sqlite3.Row
   c.executescript("CREATE TABLE List_UpgradeSpringDamper(Id INTEGER PRIMARY KEY,Ordinal INT,Level INT,IsStock INT,Price INT,FrontSpringDamperPhysicsID INT,RearSpringDamperPhysicsID INT);CREATE TABLE List_SpringDamperPhysics(SpringDamperPhysicsID INTEGER PRIMARY KEY,SpringRate REAL);INSERT INTO List_SpringDamperPhysics VALUES(1,10),(2,20);INSERT INTO List_UpgradeSpringDamper VALUES(10,"+('101' if c is self.s else '202')+",0,1,0,1,2),(11,"+('101' if c is self.s else '202')+",3,0,100,1,2);CREATE TABLE Upgrades(TypeId INT,Level INT);INSERT INTO Upgrades VALUES(13,3);CREATE TABLE List_UpgradeTireCompound(Id INT,Ordinal INT,Level INT,IsStock INT,TireCompoundID INT);")
   c.execute('alter table List_UpgradeEngineCamshaft add column Level INT default 0');c.execute('alter table List_UpgradeDrivetrainTransmission add column Level INT default 0')
  self.s.executescript("ALTER TABLE List_UpgradeSpringDamper ADD COLUMN SteeringSettingsProfileID INT DEFAULT 0;ALTER TABLE List_UpgradeSpringDamper ADD COLUMN SteerMaxAngle REAL DEFAULT 41;ALTER TABLE List_UpgradeSpringDamper ADD COLUMN SteerMaxAngleFiltered REAL DEFAULT 28;CREATE TABLE List_SteeringSettings(SteeringSettingsID INT,Name TEXT);INSERT INTO List_SteeringSettings VALUES(77,'Drift');INSERT INTO List_UpgradeSpringDamper VALUES(19,101,9,0,2200,1,2,77,55,49);")
 def report(self):
  mapping,extra=add_drift(self.s,self.t,101,202)
  calibration=adapt(self.s,self.t,101,202,mapping)
  return contract(self.s,self.t,101,202,calibration,extra),calibration
 def test_semantic_drift_gets_source_calibration_not_fixed_ids_or_angles(self):
  r,c=self.report();choice=r['choices'][0];part=choice['targetPart']
  row=dict(self.t.execute('select * from List_UpgradeSpringDamper where Id=?',(part,)).fetchone())
  self.assertEqual((row['Level'],row['Price']),(3,2200))
  self.assertNotEqual(row['FrontSpringDamperPhysicsID'],1)
  self.assertEqual(self.t.execute('select SpringRate from List_SpringDamperPhysics where SpringDamperPhysicsID=?',(row['FrontSpringDamperPhysicsID'],)).fetchone()[0],10)
  drift=next(e for e in r['entries'] if e['partId']==part)
  self.assertEqual((drift['maximumDegrees'],drift['filteredDegrees']),(55,49))
  self.assertEqual(next(e for e in r['entries'] if e['partId']==10)['filteredDegrees'],28)
  self.assertFalse(r['rearSteering']['physicalSteeringConverted'])
 def test_non_drift_profile_is_not_mistaken_for_drift_by_level(self):
  self.s.execute("update List_SteeringSettings set Name='MonsterTruck'")
  self.assertEqual(add_drift(self.s,self.t,101,202),({},[]))
  self.assertEqual(self.t.execute('select count(*) from List_UpgradeSpringDamper').fetchone()[0],2)
 def test_missing_race_menu_reported_not_guessed(self):
  self.t.execute('delete from Upgrades');mapping,notes=add_drift(self.s,self.t,101,202)
  self.assertFalse(mapping);self.assertEqual(notes[0]['status'],'UNSUPPORTED')
 def test_ambiguous_source_choice_rejected_before_target_mutation(self):
  self.s.execute('insert into List_UpgradeSpringDamper select 20,Ordinal,Level,IsStock,Price,FrontSpringDamperPhysicsID,RearSpringDamperPhysicsID,SteeringSettingsProfileID,SteerMaxAngle,SteerMaxAngleFiltered from List_UpgradeSpringDamper where Id=19')
  with self.assertRaisesRegex(ValueError,'Ambiguous source'):add_drift(self.s,self.t,101,202)
  self.assertEqual(self.t.execute('select count(*) from List_UpgradeSpringDamper').fetchone()[0],2)
 def test_filtered_sentinel_uses_source_maximum(self):
  self.s.execute('update List_UpgradeSpringDamper set SteerMaxAngleFiltered=-1')
  r,_=self.report();self.assertTrue(all(e['maximumDegrees']==e['filteredDegrees'] for e in r['entries']))
 def test_unknown_native_choice_explicitly_restores_source_stock(self):
  self.t.execute('insert into List_UpgradeSpringDamper values(15,202,4,0,500,1,2)')
  r,_=self.report();e=next(e for e in r['entries'] if e['partId']==15)
  self.assertFalse(e['sourceChoiceMapped']);self.assertEqual(e['maximumDegrees'],41)
 def test_nonfinite_and_duplicate_records_rejected(self):
  r,_=self.report();bad=copy.deepcopy(r);bad['entries'][0]['maximumDegrees']=float('nan')
  with self.assertRaises(ValueError):encode(bad)
  r['entries'].append(r['entries'][0])
  with self.assertRaises(ValueError):encode(r)
 def test_recipient_rebind_changes_every_car_and_part_then_validates(self):
  r,_=self.report()
  with tempfile.TemporaryDirectory() as d:
   own=Path(d);publish(own,r)
   mapping={str(e['partId']):e['partId']+1000 for e in r['entries']}
   result=rebind(own,r,dict(carId=999,maps={'List_UpgradeSpringDamper':mapping}))
   validate(own,result,999,mapping.values())
   raw=(own/NAME).read_bytes();self.assertEqual(raw[:8],b'FPSTEER1');self.assertEqual(struct.unpack_from('<i',raw,12)[0],999)
   self.assertEqual(r['entries'][0]['carId'],202)
   with self.assertRaisesRegex(ValueError,'Incomplete'):validate(own,result,999,[])
   (own/NAME).write_bytes(raw[:-1])
   with self.assertRaisesRegex(ValueError,'differs'):validate(own,result,999,mapping.values())
 def test_missing_recipient_mapping_does_not_publish(self):
  r,_=self.report()
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaisesRegex(ValueError,'Missing recipient'):rebind(d,r,dict(carId=999,maps={}))
   self.assertFalse((Path(d)/NAME).exists())
 def test_sidecar_is_owned_sealed_and_rejects_tampering(self):
  from install_package import allowed
  r,_=self.report()
  with tempfile.TemporaryDirectory() as d:
   files=Path(d);own=files/'mediapc/cars/own_car';own.mkdir(parents=True)
   publish(own,r);path=sidecar(files,'OWN_CAR',r)
   validate(own,r,202,[e['partId'] for e in r['entries']],path)
   allowed('mediapc/cars/own_car.fpsteering','OWN_CAR',202)
   with self.assertRaisesRegex(ValueError,'allowlist'):allowed('mediapc/cars/other_car.fpsteering','OWN_CAR',202)
   path.write_bytes(b'changed')
   with self.assertRaisesRegex(ValueError,'sidecar differs'):validate(own,r,202,[e['partId'] for e in r['entries']],path)
 def test_foreign_explicit_suspension_binding_is_refused(self):
  with self.assertRaisesRegex(ValueError,'owner mismatch'):adapt(self.s,self.t,101,202,{999:19})
  with self.assertRaisesRegex(ValueError,'source mismatch'):adapt(self.s,self.t,101,202,{11:999})
 def test_rear_profiles_include_optional_suspension_without_physics_claim(self):
  self.s.executescript('ALTER TABLE List_UpgradeSpringDamper ADD COLUMN RearSteeringSettingsID INT DEFAULT 0;CREATE TABLE List_RearSteeringSettings(Id INT,Name TEXT);INSERT INTO List_RearSteeringSettings VALUES(8,"Modern");UPDATE List_UpgradeSpringDamper SET RearSteeringSettingsID=8 WHERE Id=19;')
  r,_=self.report();self.assertEqual(r['rearSteering']['sourceProfiles'][0]['sourcePartId'],19)
  self.assertFalse(r['rearSteering']['rearWheelAnimationConverted'])

if __name__=='__main__':unittest.main()
