import unittest,tempfile,zipfile,sqlite3
from pathlib import Path
from workshop_request import prepare
from worker_process import command
from unittest.mock import patch
from contextlib import closing

class WorkshopTests(unittest.TestCase):
 def fixture(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name);archive=root/'SOURCE.zip'
  with zipfile.ZipFile(archive,'w')as z:z.writestr('SOURCE.carbin',b'fixture')
  tool=root/'ModelProbe.dll';tool.write_bytes(b'fixture')
  return root,dict(archive=str(archive),tool=str(tool),output=str(root/'new-build'),sourceGame='FH5',mode='inspect')
 def test_archive_inspection_needs_no_database(self):
  root,v=self.fixture();r=prepare(v);self.assertEqual(r['module'],'archive_inspect');self.assertIsNone(r['package']);self.assertFalse(Path(r['output']).exists())
 def test_existing_build_is_preserved(self):
  root,v=self.fixture();Path(v['output']).mkdir()
  with self.assertRaisesRegex(ValueError,'new folder'):prepare(v)
 def test_noncar_archive_refused(self):
  root,v=self.fixture()
  with zipfile.ZipFile(v['archive'],'w')as z:z.writestr('readme.txt','nothing')
  with self.assertRaisesRegex(ValueError,'car scene'):prepare(v)
 def test_unknown_worker_refused(self):
  with self.assertRaises(ValueError):command('arbitrary_script',[])
 def test_frozen_worker_uses_module_dispatch(self):
  with patch('sys.frozen',True,create=True):
   r=command('registration',['--name','A B'],Path('log.txt'));self.assertEqual(r[1:3],['--worker','registration']);self.assertEqual(r[-1],'A B')
 def test_fh5_preview_requires_prepared_runtime(self):
  root,v=self.fixture();db=root/'source.sqlite'
  with closing(sqlite3.connect(db))as c:c.executescript("CREATE TABLE Data_Car(MediaName TEXT);INSERT INTO Data_Car VALUES('SOURCE');");c.commit()
  v.update(mode='build',database=str(db))
  with patch('workshop_request.locate',return_value=root),self.assertRaisesRegex(ValueError,'Review the name'):prepare(v)

 def test_fh5_preview_explicitly_retains_donor_physics(self):
  root,v=self.fixture();archive=root/'PON_Test_82.zip';Path(v['archive']).rename(archive);(root/'granny2_x64.dll').write_bytes(b'fixture')
  v.update(archive=str(archive),mode='build',name='Test car',media='FP_Test',runtime=str(root),donor=1045)
  with patch('workshop_request.locate',return_value=root):r=prepare(v)
  self.assertEqual(r['module'],'fh5_preview');self.assertIn('Native physics',r['summary']);self.assertIn('1982',r['args']);self.assertNotIn('--source-database',r['args'])

 def test_fh5_uses_generic_matching_without_private_named_profile(self):
  root,v=self.fixture();archive=root/'PON_FirebirdTransAmKR_82.zip';Path(v['archive']).rename(archive);(root/'granny2_x64.dll').write_bytes(b'fixture')
  from roster_plan import MOUNT
  folder=root/MOUNT/'media/cars';folder.mkdir(parents=True)
  options=[dict(id=1276,media='PON_FirebirdTransAm_77',year=1977),dict(id=1045,media='PON_TransAmGTA_87',year=1987)]
  for row in options:(folder/(row['media'].lower()+'.zip')).write_bytes(b'fixture')
  v.update(archive=str(archive),mode='build',name='KITT',media='FP_KITT',runtime=str(root))
  with patch('workshop_request.locate',return_value=root),patch('workshop_request.donors',return_value=options):r=prepare(v)
  self.assertEqual(r['args'][r['args'].index('--donor-id')+1],'1276')
 def test_unknown_fh6_uses_automatic_palette_without_named_recipe(self):
  root,v=self.fixture();db=root/'source.sqlite'
  with closing(sqlite3.connect(db))as c:c.executescript("CREATE TABLE Data_Car(MediaName TEXT);INSERT INTO Data_Car VALUES('SOURCE');");c.commit()
  materials=root/'materials.zip';materials.write_bytes(b'fixture');v.update(mode='build',sourceGame='FH6',database=str(db),name='Source',media='FP_Source',runtime=str(root),materials=str(materials))
  with patch('workshop_request.locate',return_value=root):r=prepare(v)
  self.assertNotIn('--skip-factory-paints',r['args']);self.assertIn('--all-supported',r['args'])
  self.assertNotIn('--experimental-steering',r['args'])
  v['experimentalSteering']='1'
  with patch('workshop_request.locate',return_value=root):r=prepare(v)
  self.assertIn('--experimental-steering',r['args'])
