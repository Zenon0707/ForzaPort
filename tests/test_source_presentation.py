import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from source_presentation import resolve


class PresentationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name); self.archive = self.root/'media/Cars/NEW_Coupe_25.zip'
        self.archive.parent.mkdir(parents=True)
        self.locale = self.root/'media/stripped/stringtables/EN.zip'
        self.locale.parent.mkdir(parents=True); self.locale.touch()
        self.db = sqlite3.connect(':memory:'); self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE List_CarMake(ID INT, DisplayName TEXT)')
        self.db.execute("INSERT INTO List_CarMake VALUES(4,'make')")
        self.car = dict(Id=8123,MediaName=self.archive.stem,Year=2025,MakeID=4,
                        DisplayName='model',Thumbnail='game:/media/stripped/RC7/Thumbnail_8123.png')

    def call(self, name=None):
        with patch('source_presentation.text',side_effect=lambda p,t,k: {'model':'Coupe RS','make':'Example'}[k]):
            return resolve(self.db,self.car,self.archive,requested_name=name)

    def test_gui_generated_label_replaced_by_source(self):
        r=self.call(self.archive.stem.replace('_',' '))
        self.assertEqual(r['name'],'Coupe RS')
        self.assertEqual(r['nameOrigin'],'SOURCE_LOCALIZATION')

    def test_explicit_label_preserved(self):
        r=self.call('My test car');self.assertEqual(r['name'],'My test car')
        self.assertEqual(r['locale'],str(self.locale))

    def test_unavailable_locales_report_fallback(self):
        self.locale.unlink();r=self.call()
        self.assertEqual(r['nameOrigin'],'ARCHIVE_FALLBACK');self.assertTrue(r['limitations'])

    def test_bucket_and_identity_choose_exact_image(self):
        folder=self.root/'media/stripped'
        for bucket in ('RC7','RC7HiRes'):
            with zipfile.ZipFile(folder/(bucket+'.zip'),'w') as z:
                z.writestr('Thumbnail_8123_Big.swatchbin',b'source')
                z.writestr('Thumbnail_123_Big.swatchbin',b'wrong')
        r=self.call();self.assertEqual(set(r['thumbnails']),{'RC0','RC0HiRes'})
        self.assertTrue(r['thumbnails']['RC0'].endswith('RC7.zip'))

    def test_wrong_vehicle_image_not_used(self):
        with zipfile.ZipFile(self.root/'media/stripped/RC7.zip','w') as z:
            z.writestr('Thumbnail_999_Big.swatchbin',b'wrong')
        self.assertEqual(self.call()['thumbnails'],{})

    def test_ambiguous_image_rejected(self):
        with zipfile.ZipFile(self.root/'media/stripped/RC7.zip','w') as z:
            for prefix in ('a/','b/'):z.writestr(prefix+'Thumbnail_8123_Big.swatchbin',b'data')
        with self.assertRaisesRegex(ValueError,'Ambiguous'):self.call()

    def test_make_and_year_not_duplicated(self):
        with patch('source_presentation.text',side_effect=lambda p,t,k: {'model':'2025 Example Coupe','make':'Example'}[k]):
            r=resolve(self.db,self.car,self.archive)
        self.assertEqual(r['name'],'Coupe')

    def test_metadata_prefix_orders_and_internal_model_words(self):
        from source_presentation import model_label
        for label in ['2025 Example Coupe RS','Example 2025 Coupe RS','Coupe RS']:
            self.assertEqual(model_label(label,'Example',2025),'Coupe RS')
        self.assertEqual(model_label('Example 2000 Edition','Example',2025),'2000 Edition')
        self.assertEqual(model_label('Exampleton Coupe','Example',2025),'Exampleton Coupe')
        self.assertEqual(model_label('Coupe Example Edition','Example',2025),'Coupe Example Edition')
