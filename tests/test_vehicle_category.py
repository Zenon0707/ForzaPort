import json,sqlite3,struct,tempfile,unittest,zipfile
from pathlib import Path
from vehicle_category import adapt,audit,compact_strings,catalog
from string_table_codec import add,hash16
from test_label_update import fixture


def compact(entries):
 chunks=[]
 for names in (False,True):
  pool=bytearray();rows=[]
  for key,name,value in entries:
   rows.append((key,len(pool)));pool.extend((name if names else value).encode()+b"\0")
  body=b"".join(struct.pack('<II',*r) for r in rows)+pool
  chunks.append(struct.pack('<III',len(body),len(pool),len(rows))+body)
 title=b'CarBuckets';header=b'\x00\x08'+title+bytes(128-len(title))+struct.pack('<HII',2,140,140+len(chunks[0]))
 return header+b''.join(chunks)

class CategoryTests(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
  self.s=sqlite3.connect(':memory:');self.t=sqlite3.connect(':memory:');self.addCleanup(self.s.close);self.addCleanup(self.t.close)
  for db in (self.s,self.t):db.executescript('CREATE TABLE Data_Car(Id INT);INSERT INTO Data_Car VALUES(1),(2);CREATE TABLE CarBuckets(Id INT,Name TEXT,ParentBucketId INT);CREATE TABLE Data_Car_Buckets(CarId INT,CarBucket INT,BucketHero INT);')
  self.s.executescript('INSERT INTO Data_Car_Buckets VALUES(1,37,1);');self.t.executescript('INSERT INTO Data_Car_Buckets VALUES(1,19,0),(2,19,1);')
  self.source_locale=self.root/'source.zip';self.native_locale=self.root/'native.zip'
  self.source('Super GT');self.native([(9,'GT Cars',0),(2,'Sports Cars',0),(19,'Super Saloons',2),(37,'Unrelated',2),(62,'Super GT',9)])
 def source(self,label):
  entries=[(100,'IDS_Name_2','GT Cars'),(200,'IDS_Name_37',label)]
  self.s.execute('DELETE FROM CarBuckets');self.s.executemany('INSERT INTO CarBuckets VALUES(?,?,?)',[(2,'_&'+str(123<<32|100),0),(37,'_&'+str(123<<32|200),2)])
  with zipfile.ZipFile(self.source_locale,'w') as z:z.writestr('CarBuckets.str',compact(entries))
 def native(self,rows):
  data,_=add(fixture(),{'IDS_Name_'+str(i):label for i,label,parent in rows})
  self.t.execute('DELETE FROM CarBuckets');self.t.executemany('INSERT INTO CarBuckets VALUES(?,?,?)',[(i,'_&'+str(hash16('CarBuckets')<<16|hash16('IDS_Name_'+str(i))),parent) for i,label,parent in rows])
  with zipfile.ZipFile(self.native_locale,'w') as z:z.writestr('CarBuckets.str',data)
 def run_adapt(self):return adapt(self.s,self.t,1,2,self.source_locale,self.native_locale)
 def test_semantics_not_equal_numeric_ids_and_no_other_car_changes(self):
  before=self.t.execute('SELECT * FROM CarBuckets').fetchall();r=self.run_adapt()
  self.assertEqual(self.t.execute('SELECT CarBucket,BucketHero FROM Data_Car_Buckets WHERE CarId=2').fetchall(),[(62,0)])
  self.assertEqual(self.t.execute('SELECT CarBucket FROM Data_Car_Buckets WHERE CarId=1').fetchall(),[(19,)])
  self.assertEqual(before,self.t.execute('SELECT * FROM CarBuckets').fetchall());self.assertTrue(r['sourceAccurate']);audit(self.t,r,2)
 def test_unknown_category_is_reported_as_donor_fallback(self):
  self.source('New FH6 category');r=self.run_adapt();self.assertFalse(r['sourceAccurate']);self.assertEqual(r['status'],'DONOR_RETAINED_UNSUPPORTED_CATEGORY');audit(self.t,r,2)
 def test_duplicate_semantic_category_refused_before_mutation(self):
  self.native([(9,'GT Cars',0),(19,'Super Saloons',9),(62,'Super GT',9),(63,'Super GT',9)])
  before=self.t.total_changes
  with self.assertRaisesRegex(ValueError,'Ambiguous'):self.run_adapt()
  self.assertEqual(before,self.t.total_changes)
 def test_hierarchy_mismatch_never_matches_same_leaf(self):
  self.native([(9,'Sports Cars',0),(19,'Super Saloons',9),(62,'Super GT',9)])
  self.assertFalse(self.run_adapt()['sourceAccurate'])
 def test_donor_membership_leak_is_caught(self):
  r=self.run_adapt();self.t.execute('UPDATE Data_Car_Buckets SET CarBucket=19 WHERE CarId=2')
  with self.assertRaisesRegex(ValueError,'donor category leaked'):audit(self.t,r,2)
 def test_missing_locale_reports_fallback(self):
  self.source_locale.unlink();self.assertFalse(self.run_adapt()['sourceAccurate'])
 def test_corrupt_native_token_is_refused(self):
  self.t.execute('UPDATE CarBuckets SET Name="_&123" WHERE Id=62')
  with self.assertRaisesRegex(ValueError,'token differs'):self.run_adapt()
 def test_orphan_source_is_refused(self):
  self.s.execute('UPDATE Data_Car_Buckets SET CarBucket=999')
  with self.assertRaisesRegex(ValueError,'Orphan'):self.run_adapt()
 def test_compact_bad_bounds_and_trailer_refused(self):
  raw=compact([(100,'IDS_Name_2','GT Cars')])
  for data in [raw[:-1],raw+b'extra']:
   with self.assertRaises(ValueError):compact_strings(data)

 def test_retro_rally_native_era_approximation_is_explicit(self):
  from vehicle_category import compatible_identity
  self.assertEqual(compatible_identity('Retro Rally',['Iconic Rally']),('90s rally',('iconic rally',)))
  self.assertEqual(compatible_identity('Rally Monsters',['Iconic Rally']),('rally monsters',('iconic rally',)))

 def test_compatible_rally_mapping_replaces_donor_and_passes_audit(self):
  self.source('Retro Rally')
  with zipfile.ZipFile(self.source_locale,'w') as z:z.writestr('CarBuckets.str',compact([(100,'IDS_Name_2','Iconic Rally'),(200,'IDS_Name_37','Retro Rally')]))
  self.native([(9,'Iconic Rally',0),(19,'Rally Monsters',9),(62,'90s Rally',9)])
  r=self.run_adapt();self.assertEqual(r['status'],'SOURCE_CATEGORY_NATIVE_COMPATIBILITY_APPROXIMATION');self.assertFalse(r['sourceAccurate']);self.assertEqual(r['after'],[dict(bucket=62,hero=0)]);audit(self.t,r,2)
