import unittest,tempfile,struct,sqlite3,json,hashlib,zipfile
from pathlib import Path
from contextlib import closing
from livery_adapter import normalize_dds,normalize_xml,FACES
from tyre_adapter import stage_tyres
from steering_adapter import suspension_steering_plan
from package_validation import validate
from asset_package import finalize

def dds():
 h=bytearray(148);h[:4]=b'DDS ';struct.pack_into('<I',h,4,124);struct.pack_into('<II',h,12,1024,2048);struct.pack_into('<I',h,28,1);h[84:88]=b'DX10';struct.pack_into('<5I',h,128,80,3,0,1,0)
 return bytes(h)+b'\0'*(2048*1024//2)
class LiveryTests(unittest.TestCase):
 def test_body_blocks_preserved(self):
  b=bytearray(dds());b[148:156]=b'\xff\xff'+b'\0'*6
  result,translation=normalize_dds(bytes(b));self.assertEqual(translation,512);self.assertEqual(result[148:156],b[148:156]);self.assertEqual(len(result),148+1024*1024//2)
 def test_discarded_pixels_refused(self):
  b=bytearray(dds());b[148+2048:148+2056]=b'\xff\xff'+b'\0'*6
  with self.assertRaises(ValueError):normalize_dds(bytes(b))
 def test_unused_nonzero_endpoint_allowed(self):
  b=bytearray(dds());b[148+2048:148+2056]=b'\0\xff'+b'\0'*6
  self.assertEqual(normalize_dds(bytes(b))[1],512)
 def test_unknown_format_refused(self):
  b=bytearray(dds());struct.pack_into('<I',b,128,81)
  with self.assertRaises(ValueError):normalize_dds(bytes(b))
 def test_projector_translation(self):
  import xml.etree.ElementTree as ET
  xml=('<masks>'+''.join('<'+f+' xorigin="-400" left="-500" right="20" yorigin="17"/>' for f in FACES)+'<glass_front/></masks>').encode()
  tree=ET.fromstring(normalize_xml(xml,512));self.assertEqual(len(tree),6);self.assertEqual(tree[0].get('xorigin'),'112.000000');self.assertEqual(tree[0].get('yorigin'),'17')
 def test_missing_projector_refused(self):
  with self.assertRaises(ValueError):normalize_xml(b'<masks/>',512)

class TyreTests(unittest.TestCase):
 def setUp(self):
  self.s=sqlite3.connect(':memory:');self.t=sqlite3.connect(':memory:');self.addCleanup(self.s.close);self.addCleanup(self.t.close)
  for c in (self.s,self.t):
   c.executescript('CREATE TABLE List_UpgradeTireCompound(Id INT,Ordinal INT,Level INT,TireCompoundID INT);CREATE TABLE List_TireCompound(TireCompoundID INT,DisplayName TEXT,FrictionMultiCurveLateralID INT,AffectCurveTempAffectWearID INT,TorqueFreeLatFrictionScale REAL);CREATE TABLE List_TireFrictionMultiCurve(FrictionMultiCurveID INT,TireFrictionCurveID0 INT,TireFrictionCurveID1 INT,MaxSlip REAL);CREATE TABLE List_TireFrictionCurve(FrictionCurveID INT,v0 REAL);CREATE TABLE List_TireAffectCurve(AffectCurveID INT,v0 REAL);')
  self.s.executescript("INSERT INTO List_UpgradeTireCompound VALUES(10,10,5,51);INSERT INTO List_TireCompound VALUES(51,'rally',1,1,1.39);INSERT INTO List_TireFrictionMultiCurve VALUES(1,1,2,10);INSERT INTO List_TireFrictionCurve VALUES(1,0.8),(2,1.2);INSERT INTO List_TireAffectCurve VALUES(1,1.5);")
  self.t.executescript("INSERT INTO List_UpgradeTireCompound VALUES(20,20,5,9),(30,30,5,9);INSERT INTO List_TireCompound VALUES(9,'native',1,1,1);INSERT INTO List_TireFrictionMultiCurve VALUES(1,1,2,5);INSERT INTO List_TireFrictionCurve VALUES(1,0.2),(2,0.4);INSERT INTO List_TireAffectCurve VALUES(1,0.5);")
 def test_isolated_graph(self):
  r=stage_tyres(self.s,self.t,10,20,[dict(targetLevel=5,sourceLevel=5)])
  self.assertEqual(self.t.execute('select TireCompoundID from List_UpgradeTireCompound where Ordinal=30').fetchone()[0],9)
  self.assertEqual(self.t.execute('select v0 from List_TireFrictionCurve where FrictionCurveID=1').fetchone()[0],0.2)
  self.assertEqual(len(r['curveCopies']),4);nid=r['parts'][0]['targetCompound'];self.assertNotEqual(nid,51)
  multi=self.t.execute('select FrictionMultiCurveLateralID from List_TireCompound where TireCompoundID=?',(nid,)).fetchone()[0]
  curves=self.t.execute('select TireFrictionCurveID0,TireFrictionCurveID1 from List_TireFrictionMultiCurve where FrictionMultiCurveID=?',(multi,)).fetchone()
  self.assertEqual([self.t.execute('select v0 from List_TireFrictionCurve where FrictionCurveID=?',(i,)).fetchone()[0] for i in curves],[0.8,1.2])
 def test_same_level_stock_and_optional_use_exact_source_part(self):
  self.s.execute('INSERT INTO List_UpgradeTireCompound VALUES(11,10,5,51)')
  with self.assertRaisesRegex(ValueError,'Source tyre choice'):stage_tyres(self.s,self.t,10,20,[dict(targetLevel=5,sourceLevel=5)])
  report=stage_tyres(self.s,self.t,10,20,[dict(targetLevel=5,sourceLevel=5,sourcePartID=10)])
  self.assertEqual(report['parts'][0]['sourceCompound'],51)
 def test_source_part_cannot_bypass_car_or_level(self):
  with self.assertRaisesRegex(ValueError,'Source tyre choice'):stage_tyres(self.s,self.t,999,20,[dict(targetLevel=5,sourceLevel=5,sourcePartID=10)])
 def test_stock_slick_and_offroad_choices_do_not_require_road_level(self):
  for source_level in (6,7):
   with self.subTest(stockLevel=source_level):
    self.s.execute('UPDATE List_UpgradeTireCompound SET Level=?',(source_level,))
    r=stage_tyres(self.s,self.t,10,20,[dict(targetLevel=5,sourceLevel=source_level,sourcePartID=10)])
    self.assertEqual(r['parts'][0]['sourceCompound'],51)
 def test_other_car_source_refused(self):
  with self.assertRaises(ValueError):stage_tyres(self.s,self.t,999,20,[dict(targetLevel=5,sourceLevel=5)])
 def test_missing_menu_choice_not_guessed(self):
  with self.assertRaises(ValueError):stage_tyres(self.s,self.t,10,20,[dict(targetLevel=107,sourceLevel=5)])

class PackageValidationTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name);self.files=self.p/'files';self.own=self.files/'mediapc/cars/zz_test';self.own.mkdir(parents=True)
  from test_model_contract import bundle
  (self.own/'ZZ_TEST.carbin').write_bytes(b'scene');(self.own/'ZZ_TEST_wheelLF.modelbin').write_bytes(bundle([b'Modl'],(0,0,0,0)))
  db=self.files/'mediapc/stripped/gamedbRC.slt';db.parent.mkdir(parents=True)
  with closing(sqlite3.connect(db)) as c,c:c.execute('create table Data_Car(Id INT,MediaName TEXT)');c.execute("insert into Data_Car values(1,'ZZ_TEST')")
  (self.p/'package.json').write_text(json.dumps(dict(newMedia='ZZ_TEST',newCarId=1)))
  finalize(self.files,'ZZ_TEST','DONOR');self.seal()
 def seal(self):
  (self.p/'payload.json').write_text(json.dumps([dict(path=p.relative_to(self.files).as_posix(),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in self.files.rglob('*') if p.is_file()]))
 def test_valid_package(self):self.assertEqual(validate(self.p)['status'],'STATIC_VALIDATION_PASSED_RUNTIME_UNVERIFIED')
 def test_archive_stale_after_loose_change(self):
  (self.own/'ZZ_TEST.carbin').write_bytes(b'new scene');self.seal()
  with self.assertRaisesRegex(ValueError,'bytes differ'):validate(self.p)
 def test_unsealed_asset_refused(self):
  (self.own/'new.modelbin').write_bytes(b'model')
  with self.assertRaisesRegex(ValueError,'Unsealed'):validate(self.p)
 def test_unknown_donor_dependency_refused(self):
  (self.own/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'game:\\media\\cars\\OTHER\\texture.swatchbin\0');finalize(self.files,'ZZ_TEST','DONOR');self.seal()
  with self.assertRaisesRegex(ValueError,'Undeclared external'):validate(self.p)
 def test_binary_string_trailing_bytes_ignored(self):
  from test_model_contract import bundle
  (self.own/'texture.swatchbin').write_bytes(b'texture');(self.own/'ZZ_TEST_wheelLF.modelbin').write_bytes(bundle([b'Modl'],(0,0,0,0))+b'game:\\media\\cars\\zz_test\\texture.swatchbin*.\x7f\0');finalize(self.files,'ZZ_TEST','DONOR');self.seal();validate(self.p)
 def test_missing_texture_refused(self):
  (self.own/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'game:\\media\\cars\\zz_test\\missing.swatchbin\0');finalize(self.files,'ZZ_TEST','DONOR');self.seal()
  with self.assertRaisesRegex(ValueError,'Missing own asset'):validate(self.p)
class SteeringMappingTests(unittest.TestCase):
 def test_complete_default_and_drift_mapping(self):
  s=sqlite3.connect(':memory:');t=sqlite3.connect(':memory:');self.addCleanup(s.close);self.addCleanup(t.close);s.row_factory=t.row_factory=sqlite3.Row
  s.executescript('create table List_UpgradeSpringDamper(Id INT,Ordinal INT,Level INT,IsStock INT,SteerMaxAngle REAL,SteerMaxAngleFiltered REAL,SteeringSettingsProfileID INT);insert into List_UpgradeSpringDamper values(1,10,2,1,42,29,0),(2,10,5,0,50,50,1);')
  t.executescript('create table List_UpgradeSpringDamper(Id INT,Ordinal INT);insert into List_UpgradeSpringDamper values(11,20),(12,20),(13,20);')
  r=suspension_steering_plan(s,t,10,20,{11:1,12:1,13:2});self.assertEqual([x['maximumDegrees'] for x in r['entries']],[42,42,50]);self.assertTrue(r['writeOnEverySelection'])
  with self.assertRaises(ValueError):suspension_steering_plan(s,t,10,20,{11:1,13:2})
  with self.assertRaises(ValueError):suspension_steering_plan(s,t,10,99,{11:1,12:1,13:2})

class PaletteTests(unittest.TestCase):
 def setUp(self):
  temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.p=Path(temp.name);self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close)
  self.c.executescript('create table Combo_Colors(ID INT PRIMARY KEY,Ordinal INT,Sequence INT,Metallic INT,RGB INT,ColorClassId INT);insert into Combo_Colors values(1,20,1,0,123,17),(2,30,1,0,456,17);create table Combo_Colors_Exceptions(Ordinal INT);')
 def run_palette(self,recipes):
  from unittest.mock import patch
  from palette_adapter import stage_palette
  def helper(args,**kwargs):
   if '--manufacturer-colors' in args:
    Path(args[-1]).write_text(json.dumps({'Groups':[{'Entries':[{'MaterialNames':['Body'],'Path':'game:/materials/paint.materialbin','PreviewColor':dict(X=1,Y=0,Z=0)}]}]*3}))
   else:
    p=json.loads(Path(args[-1]).read_text());d=Path(p['output']);d.mkdir();(d/'ManufacturerColors.bin').write_bytes(b'palette');(d/'palette-report.json').write_text(json.dumps({'palettes':[1,2,3]}))
  with patch('palette_adapter.subprocess.run',side_effect=helper):return stage_palette('source','native','source materials','native materials',recipes,self.p/'own',self.p/'report','tool',self.c,20,'ZZ_TEST')
 def test_additional_palettes_get_fresh_ids(self):
  self.run_palette({'paint.materialbin':dict(nativeRecipe='white',colorClassId=17,metallic=False)})
  self.assertEqual(self.c.execute('select ID,RGB from Combo_Colors where Ordinal=30').fetchone(),(2,456))
  self.assertEqual(self.c.execute('select count(distinct ID) from Combo_Colors').fetchone()[0],4)
  self.assertEqual([r[0] for r in self.c.execute('select RGB from Combo_Colors where Ordinal=20')],[0xff0000]*3)
 def test_unmapped_finish_refused(self):
  with self.assertRaisesRegex(ValueError,'Missing native finish'):self.run_palette({})
  self.assertEqual(self.c.execute('select count(*) from Combo_Colors').fetchone()[0],2)
 def test_exception_policy_refused(self):
  self.c.execute('insert into Combo_Colors_Exceptions values(20)')
  with self.assertRaisesRegex(ValueError,'exceptions'):self.run_palette({'paint.materialbin':dict(nativeRecipe='white',colorClassId=17,metallic=False)})

if __name__=='__main__':unittest.main()
