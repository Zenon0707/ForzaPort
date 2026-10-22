import unittest
from types import SimpleNamespace
from conversion_pipeline import configure,coverage,FEATURES

class PipelineTests(unittest.TestCase):
 def test_supported_recipe_enables_existing_adapters(self):
  a=configure(SimpleNamespace(all_supported=True,name='Test',source_materials='materials.zip',texture_runtime='runtime'))
  self.assertTrue(all(getattr(a,k)for k in ('rigid_shell','source_cabin','auto_stock','auto_lights','auto_audio','auto_upgrades','auto_livery','auto_visual_upgrades')))
 def test_recipe_does_not_silently_skip_requirements(self):
  with self.assertRaises(ValueError):configure(SimpleNamespace(all_supported=True))
 def test_missing_steps_never_report_complete(self):
  r=coverage({},dict(newCarId=1,newMedia='OWN'))
  self.assertFalse(r['complete']);self.assertEqual(set(r['features']),set(FEATURES));self.assertEqual(r['features']['visualUpgrades']['status'],'UNIMPLEMENTED')
 def test_projector_colour_is_not_complete_lighting(self):
  r=coverage({'projectorColour':{'ok':True}},dict(newCarId=1,newMedia='OWN'))
  self.assertEqual(r['features']['lights']['status'],'PARTIAL')
 def test_source_aero_does_not_imply_all_bodykits(self):
  r=coverage({'sourceVisualUpgrades':{'unsupportedSourceGraphTypes':['Hood']}},dict(newCarId=1,newMedia='OWN'))
  self.assertEqual(r['features']['visualUpgrades']['status'],'PARTIAL')
 def test_owner_case_variants_are_discovered(self):
  from universal_port import owner_column
  for value in ['CarBodyID','CarBodyId','carbodyid']:self.assertEqual(owner_column(['Id',value,'Level']),value)

 def test_native_steering_does_not_claim_complete_animation_support(self):
  r=coverage({'steeringAnimation':{'status':'PARTIAL_NATIVE_STEERING_RUNTIME_UNPROVEN'}},dict(newCarId=1,newMedia='OWN'))
  self.assertEqual(r['features']['animations']['status'],'PARTIAL');self.assertEqual(r['features']['driver']['status'],'UNIMPLEMENTED');self.assertFalse(r['complete'])

 def test_camera_transfer_never_claims_driver_clip_conversion(self):
  r=coverage({'cabinLocators':{'status':'STAGED_SOURCE_CABIN_LOCATORS_RUNTIME_UNPROVEN'}},dict(newCarId=1,newMedia='OWN'))
  self.assertEqual(r['features']['driver']['status'],'UNIMPLEMENTED');self.assertIn('Hips',r['features']['driver']['evidence']);self.assertEqual(r['features']['wheels']['status'],'PARTIAL')
