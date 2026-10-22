"""Isolated installer fixtures. Never touches the real game or saves."""
import contextlib,io,json,sqlite3,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import install_package as app

class InstallerTests(unittest.TestCase):
 def setUp(self):
  runtime=patch('game_runtime.check');runtime.start();self.addCleanup(runtime.stop)
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.base=Path(self.tmp.name);self.root=self.base/'test';self.root.mkdir()
  (self.root/'azimuth.exe').write_bytes(b'fixture marker, not executable')
  self.mount=self.root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount';self.mount.mkdir(parents=True)
  self.db=self.mount/'mediapc/stripped/gamedbRC.slt';self.db.parent.mkdir(parents=True)
  with contextlib.closing(sqlite3.connect(self.db)) as c, c:c.execute('create table Data_Car(Id integer primary key,MediaName text)');c.execute("insert into Data_Car values(1,'DONOR')")
  self.before=self.db.read_bytes();self.package=self.base/'package';self.files=self.package/'files';self.files.mkdir(parents=True)
  staged=self.files/'mediapc/stripped/gamedbRC.slt';staged.parent.mkdir(parents=True);staged.write_bytes(self.before)
  with contextlib.closing(sqlite3.connect(staged)) as c, c:c.execute("insert into Data_Car values(2,'ZZ_TEST')")
  own=self.files/'mediapc/cars/zz_test/a.bin';own.parent.mkdir(parents=True);own.write_bytes(b'fixture')
  rows=[dict(path=p.relative_to(self.files).as_posix(),sha256=app.sha(p)) for p in (staged,own)]
  (self.package/'payload.json').write_text(json.dumps(rows))
  (self.package/'package.json').write_text(json.dumps(dict(newMedia='ZZ_TEST',newCarId=2,baselineDatabaseSHA256=app.sha(self.db),limitations=[])))
 def run_mode(self,mode,*extra):
  with patch.object(sys,'argv',['installer',mode,'--test-root',str(self.root),'--package',str(self.package),*extra]),patch.object(app,'closed'),contextlib.redirect_stdout(io.StringIO()):app.main()
 def receipts(self):return list((self.root/'_forzaport-backups').glob('*/receipt.json'))
 def test_native_baseline_install_and_undo_preserve_original_database(self):
  native=self.mount/'media/stripped/gamedbRC.slt';native.parent.mkdir(parents=True);native.write_bytes(self.before)
  p=self.package/'package.json';m=json.loads(p.read_text());m['baselineDatabasePath']='media/stripped/gamedbRC.slt';p.write_text(json.dumps(m));self.db.unlink()
  self.run_mode('install');self.assertTrue(self.db.is_file());self.assertEqual(native.read_bytes(),self.before)
  self.run_mode('rollback','--receipt',str(self.receipts()[0]));self.assertFalse(self.db.exists());self.assertEqual(native.read_bytes(),self.before)
 def test_native_baseline_refuses_overlay_appearing_after_build(self):
  native=self.mount/'media/stripped/gamedbRC.slt';native.parent.mkdir(parents=True);native.write_bytes(self.before)
  meta=dict(baselineDatabasePath='media/stripped/gamedbRC.slt',baselineDatabaseSHA256=app.sha(native))
  with self.assertRaisesRegex(RuntimeError,'overlay appeared'):app.dependencies(meta,self.mount)
  self.db.unlink();app.dependencies(meta,self.mount)
 def test_native_baseline_rejects_untrusted_paths(self):
  with self.assertRaisesRegex(ValueError,'Unsupported baseline'):app.dependencies(dict(baselineDatabasePath='../outside',baselineDatabaseSHA256='x'),self.mount)
 def test_incomplete_adapter_refused(self):
  p=self.package/'package.json';m=json.loads(p.read_text());m['adapterBuildState']='INCOMPLETE';p.write_text(json.dumps(m))
  with self.assertRaisesRegex(ValueError,'incomplete'):self.run_mode('verify')
 def test_adapter_report_tamper_refused(self):
  p=self.package/'package.json';m=json.loads(p.read_text());m.update(adapterBuildState='COMPLETE',adapterValidationSHA256='invalid');p.write_text(json.dumps(m))
  with self.assertRaisesRegex(ValueError,'validation report changed'):self.run_mode('verify')
 def test_install_rollback_reinstall(self):
  self.run_mode('install');receipt=self.receipts()[0];self.assertEqual(json.loads(receipt.read_text())['status'],'INSTALLED_RUNTIME_UNPROVEN')
  self.run_mode('rollback','--receipt',str(receipt));self.assertEqual(self.db.read_bytes(),self.before);self.assertFalse((self.mount/'mediapc/cars/zz_test').exists());self.run_mode('install');self.assertEqual(len(self.receipts()),2)
 def test_registry_restored_on_undo(self):
  p=self.package/'package.json';m=json.loads(p.read_text());m['sourceCar']={'mediaName':'SOURCE_TEST'};p.write_text(json.dumps(m))
  registry=self.root/'_forzaport-imports.json';registry.write_text('{"version":1,"imports":{}}');before=registry.read_bytes()
  self.run_mode('install');self.assertNotEqual(registry.read_bytes(),before)
  self.run_mode('rollback','--receipt',str(self.receipts()[0]));self.assertEqual(registry.read_bytes(),before)
 def test_later_registry_change_blocks_undo(self):
  self.run_mode('install');(self.root/'_forzaport-imports.json').write_text('newer history')
  with self.assertRaisesRegex(RuntimeError,'history changed'):self.run_mode('rollback','--receipt',str(self.receipts()[0]))
 def test_corrupt_backup_blocks_undo_before_mutation(self):
  self.run_mode('install');receipt=self.receipts()[0];installed=self.db.read_bytes()
  (receipt.parent/'files/mediapc/stripped/gamedbRC.slt').write_bytes(b'corrupt backup')
  with self.assertRaisesRegex(ValueError,'Backup hash mismatch'):self.run_mode('rollback','--receipt',str(receipt))
  self.assertEqual(self.db.read_bytes(),installed)
 def test_copy_failure_restores_database(self):
  original=app.shutil.copy2
  def fail(source,target,*args,**kwargs):
   if Path(source).name=='a.bin':raise OSError('injected fixture failure')
   return original(source,target,*args,**kwargs)
  with patch.object(app.shutil,'copy2',side_effect=fail),self.assertRaises(OSError):self.run_mode('install')
  self.assertEqual(self.db.read_bytes(),self.before);self.assertFalse((self.root/'_forzaport-install.lock').exists());self.run_mode('install')
 def test_stale_database_refused(self):
  with contextlib.closing(sqlite3.connect(self.db)) as c, c:c.execute("insert into Data_Car values(3,'OTHER')")
  with self.assertRaises(RuntimeError):self.run_mode('install')
 def test_payload_tampering_refused(self):
  (self.files/'mediapc/cars/zz_test/a.bin').write_bytes(b'tampered')
  with self.assertRaises(ValueError):self.run_mode('install')
 def test_newer_changes_block_rollback(self):
  self.run_mode('install');self.db.write_bytes(b'newer changes')
  with self.assertRaises(RuntimeError):self.run_mode('rollback','--receipt',str(self.receipts()[0]))
 def test_target_lock_blocks_concurrent_install(self):
  with app.target_lock(self.root),self.assertRaises(FileExistsError):self.run_mode('install')
 def test_path_escape_refused(self):
  with self.assertRaises(ValueError):app.allowed('../outside','ZZ_TEST',2)
 def test_stale_model_header_blocks_install_before_mutation(self):
  from test_model_contract import bundle
  target=self.files/'mediapc/cars/zz_test/exhaust.modelbin';target.write_bytes(bundle([b'Modl',b'Mesh',b'VerB'],(1,3,0,0)))
  rows=json.loads((self.package/'payload.json').read_text());rows.append(dict(path=target.relative_to(self.files).as_posix(),sha256=app.sha(target)));(self.package/'payload.json').write_text(json.dumps(rows))
  with self.assertRaisesRegex(ValueError,'header counts'):self.run_mode('install')
  self.assertEqual(self.db.read_bytes(),self.before);self.assertEqual(self.receipts(),[])
 def test_stale_archived_model_header_blocks_install(self):
  import zipfile
  from test_model_contract import bundle
  target=self.files/'mediapc/cars/ZZ_TEST.zip'
  with zipfile.ZipFile(target,'w') as z:z.writestr('exhaust.modelbin',bundle([b'Modl',b'Mesh',b'VerB'],(1,3,0,0)))
  rows=json.loads((self.package/'payload.json').read_text());rows.append(dict(path=target.relative_to(self.files).as_posix(),sha256=app.sha(target)));(self.package/'payload.json').write_text(json.dumps(rows))
  with self.assertRaisesRegex(ValueError,'header counts'):self.run_mode('install')
  self.assertEqual(self.db.read_bytes(),self.before);self.assertEqual(self.receipts(),[])
class AssetUpdateTests(InstallerTests):
 def prepare_update(self):
  self.run_mode('install')
  staged=self.files/'mediapc/stripped/gamedbRC.slt';staged.unlink()
  own=self.files/'mediapc/cars/zz_test/a.bin';own.write_bytes(b'updated assembly')
  rel=own.relative_to(self.files).as_posix()
  (self.package/'payload.json').write_text(json.dumps([dict(path=rel,sha256=app.sha(own))]))
  meta=dict(operation='update-assets',newMedia='ZZ_TEST',newCarId=2,baselineDatabaseSHA256=app.sha(self.db),baselineTargets=[dict(path=rel,sha256=app.sha(self.mount/rel))],limitations=[])
  (self.package/'package.json').write_text(json.dumps(meta))
  return rel
 def test_asset_update_preserves_database_and_rolls_back(self):
  rel=self.prepare_update();before=self.db.read_bytes();self.run_mode('install')
  self.assertEqual(self.db.read_bytes(),before);self.assertEqual((self.mount/rel).read_bytes(),b'updated assembly')
  receipt=next(p for p in self.receipts() if len(json.loads(p.read_text())['files'])==1)
  self.run_mode('rollback','--receipt',str(receipt));self.assertEqual((self.mount/rel).read_bytes(),b'fixture');self.assertEqual(self.db.read_bytes(),before)
 def test_asset_update_rejects_changed_target(self):
  rel=self.prepare_update();(self.mount/rel).write_bytes(b'newer live asset')
  with self.assertRaises(RuntimeError):self.run_mode('install')
 def test_asset_update_rejects_shared_database_payload(self):
  self.prepare_update();staged=self.files/'mediapc/stripped/gamedbRC.slt';staged.write_bytes(self.db.read_bytes())
  rows=json.loads((self.package/'payload.json').read_text());rows.append(dict(path=staged.relative_to(self.files).as_posix(),sha256=app.sha(staged)));(self.package/'payload.json').write_text(json.dumps(rows))
  with self.assertRaises(ValueError):self.run_mode('install')
 def test_asset_update_rejects_missing_snapshots(self):
  self.prepare_update();meta=json.loads((self.package/'package.json').read_text());meta.pop('baselineTargets');(self.package/'package.json').write_text(json.dumps(meta))
  with self.assertRaises(ValueError):self.run_mode('install')

if __name__=='__main__':unittest.main()


