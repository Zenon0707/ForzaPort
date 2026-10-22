import json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from automatic_visual_upgrades import stage

class BodyKitOrchestrationTests(unittest.TestCase):
 def fixture(self,ordinal):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
  source=p/'source.sqlite'
  with sqlite3.connect(source) as db:db.executescript('CREATE TABLE List_UpgradeCarBody(Id INT,Ordinal INT,CarBodyID INT,IsStock INT);INSERT INTO List_UpgradeCarBody VALUES(10,1,100,1),(11,1,101,0);')
  db.close()
  archive=p/'source.zip'
  with zipfile.ZipFile(archive,'w') as z:z.writestr('SOURCE.carbin',b'scene fixture')
  inventory=dict(ordinal=ordinal,media='SOURCE',parts=[dict(type='CarBody',upgrades=[dict(Id=10,IsStock=True),dict(Id=11,IsStock=False)],shared=[])])
  def run(args,**kwargs):
   if '--source-upgrade-inventory' in args:Path(args[-1]).write_text(json.dumps(inventory))
  return p,source,archive,run
 def test_normal_visual_pipeline_invokes_body_migration(self):
  p,source,archive,run=self.fixture(1)
  with patch('automatic_visual_upgrades.run_process',side_effect=run),patch('bodykit_conversion.stage',return_value={'bodyKitGraph':True}) as kits:
   result=stage(source,archive,p/'target.sqlite',1,2,p/'own',p/'native.zip',p/'ModelProbe.dll',p/'output')
  self.assertTrue(result['bodyKitGraph']);kits.assert_called_once()
  self.assertEqual(kits.call_args.args[-2]['bodyVariants'],[100,101])
 def test_identity_mismatch_stops_before_migration(self):
  p,source,archive,run=self.fixture(99)
  with patch('automatic_visual_upgrades.run_process',side_effect=run),patch('bodykit_conversion.stage') as kits:
   with self.assertRaisesRegex(ValueError,'identity mismatch'):stage(source,archive,p/'target.sqlite',1,2,p/'own',p/'native.zip',p/'ModelProbe.dll',p/'output')
   kits.assert_not_called()
