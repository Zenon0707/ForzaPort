import unittest
from bodykit_graph import analyse
class BodyGraphTests(unittest.TestCase):
 def fixture(self):
  def u(i,body,stock,parent):return dict(Id=i,CarBodyId=body,IsStock=stock,ParentIsStock=parent)
  return dict(parts=[dict(type='CarBody',upgrades=[u(10,-1,True,True),u(20,-1,False,True)],shared=[]),dict(type='Hood',upgrades=[u(1,10,True,True),u(2,20,True,False),u(3,10,False,True)],shared=[])])
 def test_choices_are_scoped_by_body(self):
  r=analyse(self.fixture(),10,{10:10,20:20});self.assertTrue(r['requiresBodyOwnerMigration']);self.assertEqual(r['selections'][0]['choices'],[1,3]);self.assertEqual(r['selections'][1]['choices'],[2])
 def test_unknown_body_refused(self):
  f=self.fixture();f['parts'][1]['upgrades'][0]['CarBodyId']=99
  with self.assertRaises(ValueError):analyse(f,10,{10:10,20:20})
 def test_ambiguous_defaults_refused(self):
  f=self.fixture();f['parts'][1]['upgrades'][2]['IsStock']=True
  with self.assertRaisesRegex(ValueError,'ambiguous'):analyse(f,10,{10:10,20:20})
 def test_dangling_shared_reference_refused(self):
  f=self.fixture();f['parts'][1]['shared']=[dict(UpgradeIds=[99],Path='hood.modelbin')]
  with self.assertRaisesRegex(ValueError,'Dangling'):analyse(f,10,{10:10,20:20})
