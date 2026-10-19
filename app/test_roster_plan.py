import sqlite3,tempfile,unittest
from pathlib import Path
from roster_plan import locate,plan,MOUNT
class RosterTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.root=self.base/'azimuth-windows';self.root.mkdir();(self.root/'azimuth.exe').touch();self.db=self.root/MOUNT/'media/stripped/gamedbRC.slt';self.db.parent.mkdir(parents=True)
  for p in [self.db,self.base/'source.sqlite']:
   c=sqlite3.connect(p);c.execute('create table Data_Car(Id INT,MediaName TEXT,Year INT)');c.execute('insert into Data_Car values(1,"CAR",2021)');c.commit();c.close()
  self.source=self.base/'source.sqlite'
 def test_nested_stock_detected(self):self.assertEqual(locate(self.base),self.root)
 def test_add_keeps_matching_native(self):self.assertEqual(plan(self.base,self.source,['CAR'],'add')['operations'][0]['action'],'ADD_SEPARATE_IDENTITY')
 def test_merge_plans_match(self):self.assertEqual(plan(self.base,self.source,['CAR'],'merge')['operations'][0]['action'],'REPLACE_MATCHED_IDENTITY')
 def test_replace_is_preview_only(self):
  r=plan(self.base,self.source,['CAR'],'replace');self.assertTrue(r['hideNativeRoster']);self.assertFalse(r['installationReady']);self.assertFalse((self.root/MOUNT/'mediapc').exists())
 def test_unknown_selection_refused(self):
  with self.assertRaises(ValueError):plan(self.base,self.source,['NO'],'add')
if __name__=='__main__':unittest.main()
