import unittest
from cabin_locators import translate,validate_revision

def locator(x=0,name="carLocator_seatCamLF",guid="keep"):
 attrs=" ".join(f'value._{i}{j}="{x if (i,j)==(4,1) else int(i==j)}"' for i in range(1,5) for j in range(1,5))
 return f'<Locator Version="3"><GUID value="{guid}"/><Name value="{name}"/><SceneTransform {attrs}/><AttachToBone BoneName="<root>" Snap="0"/></Locator>'

class LocatorTests(unittest.TestCase):
 def test_source_position_preserves_native_guids_and_other_locators(self):
  original=locator()+locator(1,name="Audio_Engine");result,rows=translate(original,locator(.4,guid="discard"))
  self.assertEqual(len(rows),1);self.assertIn('value="keep"',result);self.assertNotIn('discard',result);self.assertTrue(result.endswith(locator(1,name="Audio_Engine")))
 def test_unrelated_changes_are_rejected(self):
  with self.assertRaisesRegex(ValueError,"Unrelated"):validate_revision(locator(),locator(guid="changed"))
 def test_large_displacement_rejected(self):
  with self.assertRaisesRegex(ValueError,"displacement"):translate(locator(),locator(3))
 def test_nonfinite_and_ambiguous_are_rejected(self):
  for source in [locator(float("nan")),locator()+locator()]:
   with self.assertRaises(ValueError):translate(locator(),source)
 def test_bone_attached_locator_rejected(self):
  with self.assertRaisesRegex(ValueError,"root transform"):translate(locator(),locator().replace('BoneName="<root>"','BoneName="door"'))
