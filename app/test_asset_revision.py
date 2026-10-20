import json,sqlite3,tempfile,unittest
from contextlib import closing
from pathlib import Path
from asset_revision import build
from install_package import sha
from roster_plan import MOUNT

class RevisionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.root=self.base/'game';self.root.mkdir();(self.root/'azimuth.exe').touch();self.mount=self.root/MOUNT
  for rel in ['media/stripped/gamedbRC.slt','mediapc/stripped/gamedbRC.slt']:
   path=self.mount/rel;path.parent.mkdir(parents=True,exist_ok=True)
   with closing(sqlite3.connect(path)) as db,db:db.execute('CREATE TABLE Data_Car(Id INT,MediaName TEXT)');db.execute("INSERT INTO Data_Car VALUES(2,'ZZ_TEST')")
  self.own=self.mount/'mediapc/cars/zz_test';self.own.mkdir(parents=True);(self.own/'ZZ_TEST.carbin').write_bytes(b'scene');(self.own/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'wheel')
  native=self.mount/'media/cars/DONOR.zip';native.parent.mkdir(parents=True);native.write_bytes(b'native')
  self.revision=self.base/'revision';self.revision.mkdir();self.inputs=[dict(path='ZZ_TEST.carbin',sha256=sha(self.own/'ZZ_TEST.carbin'))]
 def report(self):
  (self.revision/'revision.json').write_text(json.dumps(dict(inputs=self.inputs,limitations=['fixture'])))
 def run_build(self):self.report();return build(self.root,'ZZ_TEST',2,'DONOR',self.revision,self.base/'output')
 def test_new_texture_is_snapshotted_without_live_changes(self):
  path=self.revision/'source_textures/test.swatchbin';path.parent.mkdir();path.write_bytes(b'converted texture');self.inputs.append(dict(path='source_textures/test.swatchbin',sha256=None))
  before=sha(self.mount/'mediapc/stripped/gamedbRC.slt');package=self.run_build();meta=json.loads((package/'package.json').read_text())
  self.assertFalse((self.own/'source_textures').exists());self.assertEqual(before,sha(self.mount/'mediapc/stripped/gamedbRC.slt'))
  self.assertTrue(any(r['path'].endswith('test.swatchbin') and r['sha256'] is None for r in meta['baselineTargets']))
 def test_unproven_asset_rejected(self):
  (self.revision/'ZZ_TEST.carbin').write_bytes(b'new scene');(self.revision/'other.modelbin').write_bytes(b'unknown')
  with self.assertRaisesRegex(ValueError,'baseline proof'):self.run_build()
 def test_changed_input_rejected(self):
  (self.own/'ZZ_TEST.carbin').write_bytes(b'newer scene')
  with self.assertRaisesRegex(ValueError,'input changed'):self.run_build()
 def test_duplicate_input_rejected(self):
  self.inputs.append(dict(self.inputs[0]))
  with self.assertRaisesRegex(ValueError,'duplicate'):self.run_build()
if __name__=='__main__':unittest.main()
