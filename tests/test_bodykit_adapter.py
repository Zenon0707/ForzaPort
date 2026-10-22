import copy,json,sqlite3,unittest
from bodykit_adapter import stage,audit,rebind
from bodykit_graph import analyse
from registration_delta import schema,counter

class BodyKitAdapterTests(unittest.TestCase):
 def fixture(self):
  def db(car,body):
   c=sqlite3.connect(':memory:');self.addCleanup(c.close)
   c.executescript('CREATE TABLE Data_Car(Id INTEGER PRIMARY KEY);CREATE TABLE Data_CarBody(Id INTEGER PRIMARY KEY,Width REAL);CREATE TABLE List_UpgradeCarBody(Id INTEGER PRIMARY KEY,Ordinal INT,CarBodyID INT,IsStock INT,Level INT,Price INT);CREATE TABLE List_AeroPhysics(AeroPhysicsID INTEGER PRIMARY KEY,Drag REAL);CREATE TABLE List_UpgradeCarBodyFrontBumper(Id INTEGER PRIMARY KEY,CarBodyID INT,IsStock INT,Level INT,AeroPhysicsID INT);CREATE TABLE List_UpgradeRearWing(Id INTEGER PRIMARY KEY,Ordinal INT,IsStock INT,Level INT,AeroPhysicsID INT);INSERT INTO List_AeroPhysics VALUES(1,0.1);')
   c.execute('INSERT INTO Data_Car VALUES(?)',(car,));c.execute('INSERT INTO Data_CarBody VALUES(?,1.8)',(body,));c.execute('INSERT INTO List_UpgradeCarBody VALUES(?,?,?,?,0,0)',(body,car,body,1))
   c.execute('INSERT INTO List_UpgradeCarBodyFrontBumper VALUES(?,?,1,0,1)',(body,body));c.execute('INSERT INTO List_UpgradeRearWing VALUES(?,?,1,0,1)',(body,car));c.commit();return c
  s,t=db(10,100),db(20,200)
  s.execute('INSERT INTO Data_CarBody VALUES(101,2.1)');s.execute('INSERT INTO List_UpgradeCarBody VALUES(110,10,101,0,1,500)');s.execute('INSERT INTO List_UpgradeCarBodyFrontBumper VALUES(110,101,1,0,1)');s.execute('INSERT INTO List_UpgradeCarBodyFrontBumper VALUES(111,101,0,1,1)')
  def u(i,b,stock,parent):return dict(Id=i,CarBodyId=b,IsStock=stock,ParentIsStock=parent,models=[])
  inv=dict(parts=[dict(type='CarBody',upgrades=[u(100,-1,1,1),u(110,-1,0,1)],shared=[]),dict(type='FrontBumper',upgrades=[u(100,100,1,1),u(110,101,1,0),u(111,101,0,0)],shared=[]),dict(type='RearWing',upgrades=[u(100,-1,1,1)],shared=[])])
  return s,t,inv,analyse(inv,100,{100:100,110:101})
 def test_new_kit_owner_and_dependent_defaults_are_translated(self):
  s,t,inv,g=self.fixture();report=stage(s,t,10,20,inv,g,{})
  self.assertEqual(len(report['bodyOwners']),2);kit=report['bodyOwners'][101]
  self.assertNotEqual(kit,101);self.assertEqual(t.execute('SELECT Width FROM Data_CarBody WHERE Id=?',(kit,)).fetchone()[0],2.1)
  self.assertEqual(t.execute('SELECT count(*) FROM List_UpgradeCarBodyFrontBumper WHERE CarBodyID=?',(kit,)).fetchone()[0],2)
  binding=next(x for x in report['bindings'] if x['type']=='FrontBumper' and x['sourcePart']==110)
  self.assertTrue(binding['isStock']);self.assertFalse(binding['parentIsStock']);self.assertEqual(binding['carBodyId'],kit)
  self.assertTrue(report['bodyKitGraph']);audit(t,report)
 def test_geometry_failure_rolls_back_all_body_mutations(self):
  s,t,inv,g=self.fixture();inv['parts'][0]['shared']=[dict(UpgradeIds=[110],Path='kit.modelbin')]
  before={x:counter(t,x) for x in schema(t)}
  with self.assertRaisesRegex(ValueError,'geometry'):stage(s,t,10,20,inv,g,{})
  self.assertEqual(before,{x:counter(t,x) for x in schema(t)})
 def test_shared_native_body_owner_is_refused(self):
  s,t,inv,g=self.fixture();t.execute('INSERT INTO List_UpgradeCarBody VALUES(201,21,200,1,0,0)')
  with self.assertRaisesRegex(ValueError,'Shared'):stage(s,t,10,20,inv,g,{})
 def test_source_scene_database_mismatch_is_refused(self):
  s,t,inv,g=self.fixture();inv['parts'][0]['upgrades'][1]['Id']=999
  with self.assertRaisesRegex(ValueError,'DB/scene'):stage(s,t,10,20,inv,g,{})
 def test_missing_default_cannot_leave_partial_database(self):
  s,t,inv,g=self.fixture();s.execute('DELETE FROM List_UpgradeCarBodyFrontBumper WHERE Id=110');before={x:counter(t,x) for x in schema(t)}
  with self.assertRaisesRegex(ValueError,'default'):stage(s,t,10,20,inv,g,{})
  self.assertEqual(before,{x:counter(t,x) for x in schema(t)})
 def test_portable_rebase_updates_all_body_and_part_proofs(self):
  s,t,inv,g=self.fixture();report=stage(s,t,10,20,inv,g,{})
  maps={'Data_CarBody':{str(v):v+500 for v in report['bodyOwners'].values()}}
  from bodykit_adapter import PARTS
  for b in report['bindings']:maps.setdefault(PARTS[b['type']],{})[str(b['targetPart'])]=b['targetPart']+900
  old=copy.deepcopy(report);rebind(report,maps)
  for a,b in zip(old['bindings'],report['bindings']):
   self.assertEqual(b['targetPart'],a['targetPart']+900)
   self.assertEqual(b['carBodyId'],a['carBodyId']+500 if a['carBodyId']>0 else -1)
  self.assertEqual(set(report['bodyOwners'].values()),{v+500 for v in old['bodyOwners'].values()})
 def test_donor_choice_leakage_and_wrong_kit_owner_are_rejected(self):
  s,t,inv,g=self.fixture();report=stage(s,t,10,20,inv,g,{})
  t.execute('INSERT INTO List_UpgradeCarBodyFrontBumper VALUES(999,200,0,5,1)')
  with self.assertRaisesRegex(ValueError,'donor'):audit(t,report)
  t.execute('DELETE FROM List_UpgradeCarBodyFrontBumper WHERE Id=999')
  b=next(x for x in report['bindings'] if x['type']=='FrontBumper' and x['carBodyId']!=200)
  t.execute('UPDATE List_UpgradeCarBodyFrontBumper SET CarBodyID=200 WHERE Id=?',(b['targetPart'],))
  with self.assertRaisesRegex(ValueError,'owner'):audit(t,report)
