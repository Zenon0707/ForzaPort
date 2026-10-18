import sqlite3,unittest
from audio_adapter import choose_sound
class AudioTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.c.row_factory=sqlite3.Row;self.addCleanup(self.c.close);self.c.executescript("create table Data_Engine(EngineID integer,MediaName text,EngineName text,ConfigID integer,CylinderID integer,AspirationID_Stock integer);insert into Data_Engine values(1,'TOY_2000GT_69','donor',3,3,1),(2,'TOY_SupraRZ_98','donor',3,3,3),(3,'VW_BoraVR6_03','donor',1,3,1),(4,'NIS_370Z_10','donor',1,3,1);")
 def source(self,media,cfg,asp):return dict(EngineID=42,MediaName=media,EngineName='SOURCE LABEL',ConfigID=cfg,CylinderID=3,AspirationID_Stock=asp)
 def test_supra_family_avoids_old_na_donor(self):self.assertEqual(choose_sound(self.source('TOY_SupraRZHE_98',3,2),self.c)['nativeMedia'],'TOY_SupraRZ_98')
 def test_v6_preference_keeps_source_label(self):
  r=choose_sound(self.source('TOY_1_BajaTruck_93',1,1),self.c);self.assertEqual(r['nativeMedia'],'NIS_370Z_10');self.assertEqual(r['label'],'SOURCE LABEL')
 def test_exact_media_wins(self):self.assertEqual(choose_sound(self.source('TOY_2000GT_69',3,1),self.c)['nativeEngine'],1)
if __name__=='__main__':unittest.main()
