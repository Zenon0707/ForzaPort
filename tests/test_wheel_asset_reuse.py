import copy, unittest
from wheel_asset_reuse import validate

class WheelReuseTests(unittest.TestCase):
 def fixture(self):
  return [dict(bones=[dict(Name="root",ParentId=-1,matrix=[1,0,0,0,1,0,0,0,1,0,0,0]),dict(Name="unused",ParentId=0,matrix=[1,0,0,0,1,0,0,0,1,0,0,0])],bone=0,skinning=0,shader="Game:/Media/cars/_library/materials/wheelmaterials/paint_matteblack.materialbin")]
 def test_unused_donor_bone_difference_is_safe(self):
  source=self.fixture();target=copy.deepcopy(source);target[0]["bones"][1]["matrix"][-1]=2
  self.assertFalse(validate(source,target)["geometryEdited"])
 def test_used_bone_difference_is_refused(self):
  source=self.fixture();target=copy.deepcopy(source);target[0]["bones"][0]["matrix"][-1]=2
  with self.assertRaisesRegex(ValueError,"transform differs"):validate(source,target)
 def test_parent_difference_is_refused(self):
  source=self.fixture();source[0]["bone"]=1;target=copy.deepcopy(source);target[0]["bones"][0]["matrix"][-1]=2
  with self.assertRaisesRegex(ValueError,"transform differs"):validate(source,target)
 def test_skinned_and_car_specific_materials_are_refused(self):
  for key,value in [("skinning",4),("shader","Game:/Media/cars/other/wheel.materialbin")]:
   source=self.fixture();source[0][key]=value
   with self.assertRaises(ValueError):validate(source,self.fixture())
 def test_duplicate_target_bone_is_refused(self):
  source=self.fixture();target=copy.deepcopy(source);target[0]["bones"].append(target[0]["bones"][0])
  with self.assertRaisesRegex(ValueError,"unique target"):validate(source,target)
