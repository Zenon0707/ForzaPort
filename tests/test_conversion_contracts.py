import copy,hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from conversion_contracts import audit
from visual_upgrade_plan import TABLES

class ContractTests(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.own=Path(tmp.name);self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close)
  self.db.executescript('CREATE TABLE Data_Car_Buckets(CarId INT,CarBucket INT,BucketHero INT);INSERT INTO Data_Car_Buckets VALUES(2,62,0);CREATE TABLE CarBuckets(Id INT,Name TEXT,ParentBucketId INT);INSERT INTO CarBuckets VALUES(62,"token",9);CREATE TABLE List_UpgradeCarBody(Ordinal INT,CarBodyID INT,IsStock INT);INSERT INTO List_UpgradeCarBody VALUES(2,5,1);')
  self.db.executescript('CREATE TABLE Data_Car(Id INT,StockWheelID INT);INSERT INTO Data_Car VALUES(2,7);CREATE TABLE List_Wheels(ID INT,MediaName TEXT,IconPath TEXT);INSERT INTO List_Wheels VALUES(7,"OWN","OWN");')
  for table,key in TABLES.items():self.db.execute('CREATE TABLE "'+table+'"(Id INT,"'+key+'" INT,IsStock INT)')
  self.meta=dict(conversionContractVersion=1,newCarId=2,newMedia='OWN',donorMedia='DONOR',categoryTranslation=dict(targetCar=2,sourceAccurate=True,status='SOURCE_CATEGORY_TRANSLATED_RUNTIME_UNPROVEN',translated=[dict(targetBucket=62,sourceName='Super GT',targetName='Super GT',sourceAncestors=['GT Cars'],targetAncestors=['GT Cars'],targetToken='token',targetParent=9)],after=[dict(bucket=62,hero=0)]),driverPlacement=dict(status='DONOR_RETAINED_UNALIGNED',aligned=False,sourceAccurate=False,clips=[]),conversionCoverage=dict(features=dict(driver=dict(status='UNIMPLEMENTED'))))
 def test_camera_only_driver_cannot_be_marked_aligned(self):
  self.meta['driverPlacement']['aligned']=True
  with self.assertRaisesRegex(ValueError,'Driver alignment claimed'):audit(self.meta,self.db,self.own)
 def test_coverage_cannot_hide_unaligned_driver(self):
  self.meta['conversionCoverage']['features']['driver']['status']='STAGED_RUNTIME_UNPROVEN'
  with self.assertRaisesRegex(ValueError,'Unaligned driver'):audit(self.meta,self.db,self.own)
 def test_unreported_driver_clip_refused(self):
  p=self.own/'scene/Drivers/default/idle.gr2';p.parent.mkdir(parents=True);p.write_bytes(b'donor')
  with self.assertRaisesRegex(ValueError,'inventory'):audit(self.meta,self.db,self.own)
 def test_changed_source_wheel_geometry_refused(self):
  original=b'verified source geometry';p=self.own/'OWN_wheelLF.modelbin';p.write_bytes(original)
  self.meta['stockWheels']=dict(status='VERIFIED_SOURCE_WHEEL_REUSED_RUNTIME_UNPROVEN',sourceSHA256=hashlib.sha256(original).hexdigest(),files=[dict(path=p.name)])
  audit(self.meta,self.db,self.own);p.write_bytes(b'donor geometry')
  with self.assertRaisesRegex(ValueError,'wheel regressed'):audit(self.meta,self.db,self.own)
 def test_missing_wheel_alias_refused(self):
  self.meta['stockWheels']=dict(status='VERIFIED_SOURCE_WHEEL_REUSED_RUNTIME_UNPROVEN',sourceSHA256='none',files=[dict(path='OWN_wheelLF.modelbin')])
  with self.assertRaisesRegex(ValueError,'alias evidence'):audit(self.meta,self.db,self.own)
 def test_donor_only_visual_choice_refused(self):
  self.meta['sourceVisualUpgrades']=dict(bindings=[]);audit(self.meta,self.db,self.own)
  self.db.execute('INSERT INTO List_UpgradeRearWing VALUES(88,2,0)')
  with self.assertRaisesRegex(ValueError,'donor-only'):audit(self.meta,self.db,self.own)
 def test_only_explicit_source_visual_bindings_are_allowed(self):
  self.meta['sourceVisualUpgrades']=dict(bindings=[dict(type='FrontBumper',targetPart=77)]);self.db.execute('INSERT INTO List_UpgradeCarBodyFrontBumper VALUES(77,5,0)');audit(self.meta,self.db,self.own)

 def test_donor_stock_wheel_database_reference_is_refused(self):
  self.db.execute('INSERT INTO List_Wheels VALUES(8,"DONOR","DONOR")');self.db.execute('UPDATE Data_Car SET StockWheelID=8 WHERE Id=2')
  with self.assertRaisesRegex(ValueError,'Stock wheel identity leaked'):audit(self.meta,self.db,self.own)
 def test_shared_stock_wheel_identity_is_refused(self):
  self.db.execute('INSERT INTO Data_Car VALUES(3,7)')
  with self.assertRaisesRegex(ValueError,'shared with another car'):audit(self.meta,self.db,self.own)
