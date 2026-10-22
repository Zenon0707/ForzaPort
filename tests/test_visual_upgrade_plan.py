import unittest
from unittest.mock import patch
import sqlite3
from visual_upgrade_plan import plan,TABLES

class VisualPlanTests(unittest.TestCase):
 def db(self):
  db=sqlite3.connect(':memory:');self.addCleanup(db.close)
  for table,key in TABLES.items():
   db.execute('CREATE TABLE "'+table+'"(Id INT,"'+key+'" INT,Level INT,IsStock INT,ManufacturerId INT)')
   db.executemany('INSERT INTO "'+table+'" VALUES(?,?,?,?,?)',[(10,1,0,1,0),(11,1,3,0,492)])
  return db
 def test_matching_catalogue_is_not_conversion_proof(self):
  s,t=self.db(),self.db();before=t.total_changes
  with patch('visual_upgrade_plan.owners',return_value={'CarBody':1}):r=plan(s,t,1,1)
  self.assertEqual(t.total_changes,before)
  self.assertTrue(all(x['action']=='withhold-unconverted-donor-choice' for x in r['choices'] if not x['stock']))
 def test_explicit_proof_is_scoped_to_table_and_identity(self):
  s,t=self.db(),self.db()
  with patch('visual_upgrade_plan.owners',return_value={'CarBody':1}):r=plan(s,t,1,1,[('List_UpgradeRearWing',11)])
  self.assertEqual(sum(x['action']=='keep-validated-conversion' for x in r['choices']),1)
 def test_ambiguous_stock_refused(self):
  s,t=self.db(),self.db();s.execute('UPDATE List_UpgradeRearWing SET IsStock=0')
  with patch('visual_upgrade_plan.owners',return_value={'CarBody':1}),self.assertRaisesRegex(ValueError,'stock'):plan(s,t,1,1)
