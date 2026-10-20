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
 def test_fh5_playable_build_not_misrepresented(self):
  root,v=self.fixture();db=root/'source.sqlite'
  with closing(sqlite3.connect(db))as c:c.executescript("CREATE TABLE Data_Car(MediaName TEXT);INSERT INTO Data_Car VALUES('SOURCE');");c.commit()
  v.update(mode='build',database=str(db))
  with self.assertRaisesRegex(ValueError,'Playable FH5'):prepare(v)
