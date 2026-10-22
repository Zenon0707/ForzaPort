import json,tempfile,unittest
from pathlib import Path
from receipt_history import history,next_operation
class ReceiptHistoryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  (self.root/'_forzaport-incremental.json').write_text(json.dumps(dict(imports={'FH6:source':dict(carId=2,mediaName='OWN')})))
 def receipt(self,n,fmt='incremental-car-v1',status='INSTALLED_RUNTIME_UNPROVEN',**extra):
  p=self.root/'_forzaport-backups'/('incremental-'+str(n))/'receipt.json';p.parent.mkdir(parents=True)
  p.write_text(json.dumps(dict(format=fmt,status=status,root=str(self.root),sourceKey='FH6:source',mediaName='OWN',carId=2,**extra)));return p
 def test_completed_undo_and_removed_import_are_not_actionable(self):
  self.receipt(1,status='ROLLED_BACK_INCREMENTALLY');self.receipt(2,fmt='incremental-undo-v1',status='UNDO_COMPLETE');p=self.receipt(3)
  rows=history(self.root);self.assertEqual([r['path'] for r in rows if r['action']],[str(p)])
  self.assertEqual(next_operation(self.root),4)
 def test_registry_mismatch_not_available_to_undo(self):
  self.receipt(1);(self.root/'_forzaport-incremental.json').write_text('{"imports":{}}')
  self.assertIsNone(history(self.root)[0]['action'])
 def test_duplicate_active_claims_both_disabled(self):
  self.receipt(1);self.receipt(2)
  self.assertTrue(all(r['action'] is None for r in history(self.root)))
 def test_human_metadata_and_display_name(self):
  self.receipt(1,operationNumber=18,createdAtUTC='2026-10-22T22:00:00+00:00',displayName='Source vehicle')
  r=history(self.root)[0];self.assertEqual(r['number'],18);self.assertEqual(r['vehicle'],'Source vehicle');self.assertIn('2026-10-22',r['date'])
 def test_pending_is_recovery_not_second_undo(self):
  self.receipt(1,status='INSTALLING');self.assertEqual(history(self.root)[0]['action'],'recover')
