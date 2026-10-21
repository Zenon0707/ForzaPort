import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from wheel_recipe_cache import apply,digest

class RecipeCacheTests(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name);self.source=self.root/'source.zip';self.source.write_bytes(b'original');self.own=self.root/'own';self.own.mkdir();(self.own/'OWN.carbin').touch();self.native=self.root/'DONOR.zip'
 def run_apply(self):
  with patch('wheel_recipe_cache.locate',return_value=self.root):return apply(self.root,self.source,self.own,self.native,self.root/'output','tool')
 def recipe(self):
  folder=self.root/'_forzaport-recipes/wheels'/digest(self.source);folder.mkdir(parents=True);(folder/'wheel.modelbin').write_bytes(b'verified');(folder/'recipe.json').write_text(json.dumps(dict(schemaVersion=1,sourceArchiveSHA256=folder.name,wheelSHA256=digest(folder/'wheel.modelbin'))));return folder
 def test_unknown_source_retains_donor_explicitly(self):
  self.assertEqual(self.run_apply()['status'],'DONOR_RETAINED')
 def test_poisoned_cache_is_not_silently_used(self):
  folder=self.recipe();(folder/'wheel.modelbin').write_bytes(b'changed')
  with self.assertRaisesRegex(ValueError,'hash/schema'):self.run_apply()
 def test_different_source_archive_cannot_reuse_old_recipe(self):
  self.recipe();self.source.write_bytes(b'new version');self.assertEqual(self.run_apply()['status'],'DONOR_RETAINED')
 def test_success_updates_every_alias_without_geometry_edits(self):
  self.recipe()
  for name in ['OWN_wheelLF.modelbin','DONOR_wheelLF.modelbin']:(self.own/name).write_bytes(b'donor')
  def stage(source,target,destination,tool):
   destination.parent.mkdir();destination.write_bytes(source.read_bytes());return dict(geometryEdited=False)
  with patch('wheel_recipe_cache.stage',side_effect=stage):report=self.run_apply()
  self.assertEqual(report['aliases'],2);self.assertFalse(report['geometryEdited'])
  self.assertTrue(all(p.read_bytes()==b'verified' for p in self.own.glob('*.modelbin')))
 def test_conflicting_aliases_refused(self):
  self.recipe();(self.own/'OWN_wheelLF.modelbin').write_bytes(b'a');(self.own/'DONOR_wheelLF.modelbin').write_bytes(b'b')
  with self.assertRaisesRegex(ValueError,'disagree'):self.run_apply()
