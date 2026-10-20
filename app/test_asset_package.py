import tempfile,unittest,zipfile
from pathlib import Path
from asset_package import finalize

class AssetPackageTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.files=Path(self.temp.name);self.root=self.files/'mediapc/cars/zz_test';self.root.mkdir(parents=True)
  (self.root/'ZZ_TEST.carbin').write_bytes(b'fixture');w=self.root/'scene/_library/scene/wheels';w.mkdir(parents=True);(w/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'fixture wheel')
 def test_archive_and_media_alias(self):
  (self.root/'DONOR.avpins').write_bytes(b'fixture');finalize(self.files,'ZZ_TEST','DONOR')
  with zipfile.ZipFile(self.files/'mediapc/cars/ZZ_TEST.zip') as z:self.assertIn('ZZ_TEST.avpins',z.namelist());self.assertIsNone(z.testzip())
  self.assertTrue((self.files/'mediapc/cars/_library/scene/wheels/ZZ_TEST.zip').exists())
 def test_duplicate_wheel_names_deduplicated(self):
  (self.root/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'fixture wheel');finalize(self.files,'ZZ_TEST','DONOR')
  with zipfile.ZipFile(self.files/'mediapc/cars/_library/scene/wheels/ZZ_TEST.zip') as z:self.assertEqual(len(z.namelist()),len(set(n.lower() for n in z.namelist())))
 def test_conflicting_wheel_names_refused(self):
  (self.root/'ZZ_TEST_wheelLF.modelbin').write_bytes(b'other')
  with self.assertRaisesRegex(ValueError,'Conflicting wheel'):finalize(self.files,'ZZ_TEST','DONOR')
 def test_shop_ao_path_preserves_stock_assets(self):
  ao=self.root/'Textures/AO/ZZ_TEST_wheelLF_AO.swatchbin';ao.parent.mkdir(parents=True);ao.write_bytes(b'original ao')
  (self.root/ao.name).write_bytes(b'original ao')
  finalize(self.files,'ZZ_TEST','DONOR')
  with zipfile.ZipFile(self.files/'mediapc/cars/_library/scene/wheels/ZZ_TEST.zip') as z:
   self.assertEqual(set(z.namelist()),{'ZZ_TEST_wheelLF.modelbin','Textures/AO/'+ao.name})
   self.assertEqual(z.read('Textures/AO/'+ao.name),b'original ao')
  with zipfile.ZipFile(self.files/'mediapc/cars/ZZ_TEST.zip') as z:
   self.assertEqual(z.read('Textures/AO/'+ao.name),b'original ao')
   self.assertEqual(z.read(ao.name),b'original ao')
 def test_conflicting_ao_aliases_refused(self):
  name='ZZ_TEST_wheelLF_AO.swatchbin';(self.root/name).write_bytes(b'first')
  nested=self.root/'Textures/AO';nested.mkdir(parents=True);(nested/name).write_bytes(b'second')
  with self.assertRaisesRegex(ValueError,'Conflicting wheel archive entry'):finalize(self.files,'ZZ_TEST','DONOR')
 def test_missing_ui_resource_refused(self):
  (self.root/'UI.xaml').write_text('<Image Source="game:/media/cars/ZZ_TEST/UI/missing.png"/>')
  with self.assertRaises(ValueError):finalize(self.files,'ZZ_TEST','DONOR')
 def test_conflicting_alias_refused(self):
  (self.root/'DONOR.avpins').write_bytes(b'original');(self.root/'ZZ_TEST.avpins').write_bytes(b'other')
  with self.assertRaises(ValueError):finalize(self.files,'ZZ_TEST','DONOR')
if __name__=='__main__':unittest.main()
