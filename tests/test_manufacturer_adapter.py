import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from manufacturer_adapter import stage


class ManufacturerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.s, self.t = sqlite3.connect(':memory:'), sqlite3.connect(':memory:')
        self.addCleanup(self.s.close); self.addCleanup(self.t.close)
        for db in (self.s, self.t):
            db.executescript('CREATE TABLE List_CarMake(ID INT,DisplayName TEXT,ManufacturerCode TEXT,'
                             'CountryID INT,IconPath TEXT,IconPathLarge TEXT,IconPathBase TEXT,Profile TEXT);'
                             'CREATE TABLE List_Country(CountryID INT,Country TEXT);'
                             'CREATE TABLE Data_Car(Id INT,MakeID INT,MakeName TEXT,MakeIcon TEXT);')
        self.s.execute("INSERT INTO List_CarMake VALUES(900,'_&1','UNFAMILIAR',77,"
                       "'game:/media/stripped/RC0/small.swatchbin','game:/media/stripped/RC0/large.swatchbin','NEW','_&2')")
        self.s.execute("INSERT INTO List_Country VALUES(77,'source-country')")
        self.t.execute("INSERT INTO List_Country VALUES(3,'native-country')")
        self.t.execute("INSERT INTO List_CarMake VALUES(5,'native-label','DONOR',3,"
                       "'game:/media/stripped/RC0/native.swatchbin','game:/media/stripped/RC0/native-big.swatchbin','DONOR','profile')")
        self.t.execute("INSERT INTO Data_Car VALUES(1,5,'donor','BOING')")

    def call(self):
        return stage(self.s, self.t, dict(MakeID=900, MakeIcon='BOING'), 1, 'NEWCAR',
                     self.root / 'files', self.root / 'mount', self.root / 'source',
                     self.root / 'tool', self.root / 'runtime', self.root / 'output')

    def converter(self, args, **kwargs):
        folder = Path(args[5]); folder.mkdir(parents=True)
        (folder / 'converted.swatchbin').write_bytes(b'converted source logo')
        (folder / 'validation.json').write_text(json.dumps(dict(rows=[dict(roundtripExact=True)])))

    def test_missing_make_allocates_namespace_and_semantic_country_without_donor_identity(self):
        def label(locale, table, token):
            return 'Source manufacturer' if table == 'List_CarMake' else 'Japan'
        with patch('manufacturer_adapter.text', side_effect=label), \
                patch('manufacturer_adapter.append_label', return_value='_&42'), \
                patch('manufacturer_adapter.run_process', side_effect=self.converter):
            report = self.call()
        self.assertTrue(report['created']); self.assertEqual(report['targetMake'], 6)
        row = self.t.execute('SELECT ManufacturerCode,CountryID,IconPath FROM List_CarMake WHERE ID=6').fetchone()
        self.assertEqual(tuple(row[:2]), ('UNFAMILIAR', 3))
        self.assertIn('newcar', row[2]); self.assertNotIn('DONOR', row[2])
        self.assertEqual(self.t.execute('SELECT MakeID,MakeName FROM Data_Car').fetchone()[:], (6, '_&42'))

    def test_missing_country_retains_native_field_and_reports_true_source(self):
        def label(locale,table,token):
            return 'Brand' if table=='List_CarMake' else ('China' if token=='source-country' else 'Japan')
        with patch('manufacturer_adapter.text',side_effect=label), patch('manufacturer_adapter.append_label',return_value='_&42'), patch('manufacturer_adapter.run_process',side_effect=self.converter):
            report=self.call()
        self.assertEqual(report['country']['sourceCountry'],'China')
        self.assertEqual(report['country']['status'],'NATIVE_COUNTRY_FALLBACK')
        self.assertFalse(report['country']['sourceAccurate'])
        self.assertEqual(self.t.execute('SELECT CountryID FROM List_CarMake WHERE ID=6').fetchone()[0],3)
        self.assertEqual(self.t.execute('SELECT count(*) FROM List_Country').fetchone()[0],1)

    def test_existing_source_make_reused_without_texture_resources(self):
        self.t.execute("UPDATE List_CarMake SET ManufacturerCode='UNFAMILIAR'")
        with patch('manufacturer_adapter.run_process') as run:
            report = self.call()
        self.assertFalse(report['created']); run.assert_not_called()
        self.assertEqual(report['targetMake'], 5)

    def test_discovered_locale_anchors_new_make_resources_outside_bundle(self):
        locale=self.root/'sourcegame/media/stripped/stringtables/EN.zip'
        with patch('manufacturer_adapter.text',side_effect=lambda p,t,k:'Brand' if t=='List_CarMake' else 'Japan'),patch('manufacturer_adapter.append_label',return_value='_&42'),patch('manufacturer_adapter.run_process',side_effect=self.converter) as run:
            stage(self.s,self.t,dict(MakeID=900,MakeIcon='BOING'),1,'NEWCAR',self.root/'files',self.root/'mount',self.root/'bundle',self.root/'tool',self.root/'runtime',self.root/'output',source_locale=locale)
        for call in run.call_args_list:
            self.assertIn('sourcegame',call.args[0][4]);self.assertNotIn('bundle',call.args[0][4])

    def test_ambiguous_source_make_refused(self):
        self.t.execute("UPDATE List_CarMake SET ManufacturerCode='UNFAMILIAR'")
        self.t.execute('INSERT INTO List_CarMake SELECT * FROM List_CarMake')
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            self.call()
