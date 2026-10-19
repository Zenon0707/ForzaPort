import tempfile,unittest,json,sqlite3
from pathlib import Path
from surface_update import build
from install_package import sha
from roster_plan import MOUNT
class SurfaceUpdateTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.root=self.base/'game';self.root.mkdir();(self.root/'azimuth.exe').touch();self.mount=self.root/MOUNT
  for rel in ['media/stripped/gamedbRC.slt','mediapc/stripped/gamedbRC.slt']:
   p=self.mount/rel;p.parent.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(p);c.execute('create table Data_Car(Id INT,MediaName TEXT)');c.execute("insert into Data_Car values(2,'ZZ_TEST')");c.commit();c.close()
  self.own=self.mount/'mediapc/cars/zz_test';self.own.mkdir(parents=True);(self.own/'ZZ_TEST.carbin').write_bytes(b'scene');self.model=self.own/'source_shell/body.modelbin';self.model.parent.mkdir();self.model.write_bytes(b'old model');(self.own/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'wheel')
  native=self.mount/'media/cars/DONOR.zip';native.parent.mkdir(parents=True);native.write_bytes(b'native fixture')
  self.repairs=self.base/'repairs';self.repairs.mkdir();(self.repairs/'source_shell').mkdir();(self.repairs/'source_shell/body.modelbin').write_bytes(b'new material recipe');(self.repairs/'ZZ_TEST.carbin').write_bytes(b'new paint assignment')
  (self.repairs/'surface-report.json').write_text(json.dumps(dict(inputSceneSHA256=sha(self.own/'ZZ_TEST.carbin'),models=[dict(model='body.modelbin',inputSHA256=sha(self.model))])))
 def run_build(self):return build(self.root,'ZZ_TEST',2,'SOURCE','DONOR',self.repairs,self.base/'out')
 def test_delta_leaves_live_database_and_models_unchanged(self):
  db=self.mount/'mediapc/stripped/gamedbRC.slt';before=sha(db);p=self.run_build();self.assertEqual(sha(db),before);self.assertEqual(self.model.read_bytes(),b'old model');rows=json.loads((p/'payload.json').read_text());self.assertFalse(any('.slt' in r['path'] for r in rows));self.assertTrue(any(r['path'].endswith('/ZZ_TEST.zip') for r in rows))
 def test_changed_input_refused(self):
  self.model.write_bytes(b'later change')
  with self.assertRaisesRegex(ValueError,'Model changed'):self.run_build()
 def test_repair_cannot_add_model(self):
  (self.repairs/'source_shell/unrelated.modelbin').write_bytes(b'other')
  with self.assertRaisesRegex(ValueError,'cannot add'):self.run_build()
if __name__=='__main__':unittest.main()
