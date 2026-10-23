import sqlite3,unittest
from pi_diagnostics import classes,translate,diagnose

class PITests(unittest.TestCase):
 def db(self,source):
  db=sqlite3.connect(':memory:');self.addCleanup(db.close)
  db.executescript('CREATE TABLE CarClasses(Id INT,DisplayName TEXT,MaxPerformanceIndex REAL,MaxDisplayPerformanceIndex INT);CREATE TABLE Data_Car(Id INT,MediaName TEXT,ClassID INT,PerformanceIndex REAL,PI INT)')
  limits=[.2874,.4003,.5069,.6058,.7012,.7931,.8862,1] if source else [.4345,.525628,.6179,.748432,.846368,.997086,1,1.1]
  labels=['D','C','B','A','S1','S2','R','X'] if source else ['D','C','B','A','S1','S2','X','R']
  db.executemany('INSERT INTO CarClasses VALUES(?,?,?,?)',[(i,'CLASS_'+label,lim,999)for i,(label,lim) in enumerate(zip(labels,limits))])
  db.execute('INSERT INTO Data_Car VALUES(1,?,?,?,?)',('SOURCE' if source else 'OWN',4,.6608 if source else .8048940545073375,758 if source else None));db.commit();return db
 def test_s1_retained(self):
  s,t=self.db(True),self.db(False);r=translate(classes(s),classes(t),4,.6608)
  self.assertEqual(r['classLabel'],'CLASS_S1');self.assertAlmostEqual(r['rawPI'],.8048940545073375)
 def test_hidden_native_r_is_not_source_r(self):
  s,t=self.db(True),self.db(False)
  with self.assertRaisesRegex(ValueError,'active semantic'):translate(classes(s),classes(t),6,.85)
 def test_readonly_diagnostic_retains_observation_separately(self):
  s,t=self.db(True),self.db(False);before=t.total_changes
  r=diagnose(s,t,1,1,{'ownedClass':'S2','origin':'user observation'})
  self.assertEqual(t.total_changes,before);self.assertEqual(r['source']['sourceCachedDisplayPI'],758);self.assertIsNone(r['runtimeCalculatedRawPI']);self.assertEqual(r['observations']['ownedClass'],'S2')
 def test_nonfinite_or_outside_refused(self):
  s,t=self.db(True),self.db(False)
  for value in [float('nan'),float('inf'),.95]:
   with self.assertRaises(ValueError):translate(classes(s),classes(t),4,value)
 def test_duplicate_band_rejected(self):
  db=self.db(True);db.execute("UPDATE CarClasses SET DisplayName='CLASS_D' WHERE Id=1")
  with self.assertRaisesRegex(ValueError,'Ambiguous'):classes(db)
 def test_badge_identity_preferred_over_localized_display_name(self):
  db=self.db(True);db.execute('ALTER TABLE CarClasses ADD COLUMN BadgeTexturePathPrefix TEXT');db.execute('UPDATE CarClasses SET BadgeTexturePathPrefix=DisplayName,DisplayName="_&localized"')
  self.assertEqual(classes(db)[0]['label'],'CLASS_D')
 def actual_display_bands(self):
  s,t=self.db(True),self.db(False)
  for db,values in [(s,[400,500,600,700,800,900,998,999]),(t,[500,600,700,800,900,998,999,999])]:
   db.executemany('UPDATE CarClasses SET MaxDisplayPerformanceIndex=? WHERE Id=?',[(v,i) for i,v in enumerate(values)])
  return s,t
 def test_supported_source_badge_survives_different_display_bands(self):
  s,t=self.actual_display_bands();r=translate(classes(s),classes(t),5,.75,871)
  self.assertEqual(r['classLabel'],'CLASS_S2');self.assertGreater(r['catalogueDisplayPI'],900)
 def test_source_r_maps_to_active_native_s2_by_display_range(self):
  s,t=self.actual_display_bands();r=translate(classes(s),classes(t),6,.85,950)
  self.assertEqual(r['classLabel'],'CLASS_S2');self.assertLess(r['rawPI'],.997086)
 def test_invalid_cached_pi_does_not_override_valid_source_band(self):
  s,t=self.actual_display_bands();r=translate(classes(s),classes(t),5,.75,400)
  self.assertEqual(r['basis'],'SEMANTIC_CLASS_RELATIVE_RAW_POSITION');self.assertEqual(r['sourceCachedDisplayPI'],400)

 def test_high_source_s1_does_not_fall_into_native_a(self):
  s,t=self.actual_display_bands();r=translate(classes(s),classes(t),4,.6946,794)
  self.assertEqual(r['classLabel'],'CLASS_S1');self.assertGreater(r['catalogueDisplayPI'],890)
  self.assertLessEqual(r['catalogueDisplayPI'],900)
