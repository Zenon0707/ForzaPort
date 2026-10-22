import tempfile,unittest
from pathlib import Path
from test_combustion_stock import fixture
from stock_audio import adapt
class CylinderAudioTests(unittest.TestCase):
 def test_missing_source_bank_family_uses_verified_native_piston_family(self):
  s,n,t=fixture(101),fixture(202),fixture(202)
  for db in (s,n,t):
   self.addCleanup(db.close)
   db.executescript('CREATE TABLE List_Cylinders(CylinderID INT,Number INT,Rotors INT);INSERT INTO List_Cylinders VALUES(3,6,0),(99,1,0);')
  s.execute('UPDATE Data_Engine SET CylinderID=99')
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);banks=root/'media/audio/fmodanthem/durango';banks.mkdir(parents=True)
   (banks/'PG_POR_Native_12.bank').write_bytes(b'synthetic bank')
   report=adapt(s,n,t,101,202,root)
  self.assertEqual(report['status'],'NATIVE_CYLINDER_AUDIO_APPROXIMATION')
  self.assertEqual(report['approximation']['sourceCylinders'],1)
  self.assertEqual(report['nativeMedia'],'POR_Native_12')
