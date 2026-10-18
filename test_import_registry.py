import sqlite3,tempfile,unittest
from pathlib import Path
from import_registry import assert_new_source,record_install
class RegistryTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close);self.db.executescript("create table Data_Car(Id integer,MediaName text);insert into Data_Car values(2,'ZZ_CANONICAL');")
 def test_installed_source_refused(self):
  record_install(self.root,'SOURCE',2,'ZZ_CANONICAL')
  with self.assertRaises(ValueError):assert_new_source(self.root,self.db,'SOURCE')
 def test_stale_record_does_not_block(self):
  record_install(self.root,'SOURCE',999,'ZZ_REMOVED');assert_new_source(self.root,self.db,'SOURCE')
 def test_explicit_duplicate_is_opt_in(self):
  record_install(self.root,'SOURCE',2,'ZZ_CANONICAL');assert_new_source(self.root,self.db,'SOURCE',True)
if __name__=='__main__':unittest.main()
