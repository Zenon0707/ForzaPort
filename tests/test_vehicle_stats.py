import sqlite3,unittest
from vehicle_stats import adapt
class StatsTests(unittest.TestCase):
 def fixture(self,source):
  c=sqlite3.connect(':memory:');self.addCleanup(c.close)
  c.executescript("create table Data_Car(Id INT,ClassID INT,PerformanceIndex REAL,Displacement INT,SimPeakPower REAL,MediaName TEXT);create table CarClasses(Id INT,Boundary REAL,Label TEXT);")
  c.executemany('insert into CarClasses values(?,?,?)',[(1,.5 if source else .6,'CLASS_C'),(4,.7 if source else .9,'CLASS_S1')])
  c.execute('insert into Data_Car values(1,?,?,?,?,?)',(4 if source else 1,.65 if source else .4,3998 if source else 1998,5219 if source else 1469,'SOURCE'if source else'OWN'));return c
 def test_semantic_class_and_stats_preserve_identity(self):
  s,t=self.fixture(True),self.fixture(False);adapt(s,t,1,1)
  r=t.execute('select ClassID,PerformanceIndex,Displacement,SimPeakPower,MediaName from Data_Car').fetchone()
  self.assertEqual(tuple(r)[::2],(4,3998,'OWN'));self.assertAlmostEqual(r[1],.825);self.assertEqual(r[3],5219)
 def test_rating_outside_class_refused(self):
  s,t=self.fixture(True),self.fixture(False);s.execute('update Data_Car set PerformanceIndex=.95')
  with self.assertRaisesRegex(ValueError,'outside'):adapt(s,t,1,1)
 def test_pi_provenance_does_not_claim_runtime_measurement(self):
  s,t=self.fixture(True),self.fixture(False);r=adapt(s,t,1,1)['piProvenance']
  self.assertEqual(r['source']['rawPI'],.65);self.assertEqual(r['nativeBefore']['rawPI'],.4)
  self.assertAlmostEqual(r['translatedCatalogue']['rawPI'],.825);self.assertIsNone(r['runtimeCalculatedRawPI'])
