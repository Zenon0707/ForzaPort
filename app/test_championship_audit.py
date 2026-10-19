import sqlite3,unittest
from championship_audit import inventory
class ChampionshipAuditTests(unittest.TestCase):
 def setUp(self):
  self.s=sqlite3.connect(':memory:');self.n=sqlite3.connect(':memory:');self.addCleanup(self.s.close);self.addCleanup(self.n.close)
  for c in [self.s,self.n]:
   c.executescript('CREATE TABLE CarBuckets(Id INT,Name TEXT,ParentBucketId INT);CREATE TABLE Data_Car(Id INT,MediaName TEXT);CREATE TABLE Data_Car_Buckets(CarId INT,CarBucket INT);CREATE TABLE CarClasses(Id INT,MaxDisplayPerformanceIndex INT);INSERT INTO CarBuckets VALUES(1,"token",0);')
  self.n.executescript('CREATE TABLE Campaigns(Id INT,CarBucket INT);CREATE TABLE AnthemEvents(AnthemEventId INT,CampaignId INT);CREATE TABLE AnthemEventRaces(AnthemEventId INT);INSERT INTO Campaigns VALUES(7,1);INSERT INTO AnthemEvents VALUES(8,7);INSERT INTO AnthemEventRaces VALUES(8);')
 def test_media_identity_and_campaign_chain(self):
  self.s.executescript('INSERT INTO Data_Car VALUES(100,"CAR_A");INSERT INTO Data_Car_Buckets VALUES(100,1);')
  self.n.executescript('INSERT INTO Data_Car VALUES(999,"car_a");INSERT INTO Data_Car_Buckets VALUES(999,1);')
  r=inventory(self.s,self.n)['categories'][0]['candidates'][0]
  self.assertEqual((r['sharedMediaVotes'],r['campaigns'],r['events'],r['raceRows']),(1,1,1,1))
 def test_coincident_car_id_is_not_identity(self):
  self.s.executescript('INSERT INTO Data_Car VALUES(100,"CAR_A");INSERT INTO Data_Car_Buckets VALUES(100,1);')
  self.n.executescript('INSERT INTO Data_Car VALUES(100,"CAR_B");INSERT INTO Data_Car_Buckets VALUES(100,1);')
  self.assertEqual(inventory(self.s,self.n)['categories'][0]['status'],'NO_SHARED_CAR_EVIDENCE')
 def test_ambiguous_native_media_is_withheld(self):
  self.s.executescript('INSERT INTO Data_Car VALUES(100,"CAR_A");INSERT INTO Data_Car_Buckets VALUES(100,1);')
  self.n.executescript('INSERT INTO Data_Car VALUES(100,"CAR_A"),(101,"car_a");INSERT INTO Data_Car_Buckets VALUES(100,1),(101,1);')
  self.assertEqual(inventory(self.s,self.n)['categories'][0]['candidates'],[])
 def test_orphans_reported(self):
  self.s.execute('INSERT INTO Data_Car_Buckets VALUES(100,999)')
  self.assertEqual(inventory(self.s,self.n)['orphanBucketReferences']['source'],[999])
if __name__=='__main__':unittest.main()
