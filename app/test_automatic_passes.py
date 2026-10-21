from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from factory_paints import stage as factory_stage
from forza_port import resolve_input
from palette_adapter import automatic_recipe


class AutomaticPassTests(unittest.TestCase):
    def test_unfamiliar_factory_palette_never_loads_named_profiles(self):
        with patch('factory_paints.stage_palette',return_value={}) as run:
            report=factory_stage('UNFAMILIAR.zip','native.zip','source materials','native materials',
                                 'own','out','tool',None,2,'NEW')
        self.assertIsNone(run.call_args.args[4])
        self.assertFalse(report['recipeRequired'])
        self.assertIn('flattened',report['policy'])

    def test_colour_class_comes_from_native_rgb_not_source_id_or_name(self):
        with sqlite3.connect(':memory:') as db:
            db.executescript('CREATE TABLE Combo_Colors(ColorClassId INT,RGB INT);'
                             'INSERT INTO Combo_Colors VALUES(50,255),(900,16711680);')
            self.assertEqual(automatic_recipe([1,0,0],db)['colorClassId'],900)
            self.assertFalse(automatic_recipe([1,0,0],db)['metallic'])
            with self.assertRaises(ValueError):automatic_recipe([float('nan'),0,0],db)

    def test_readable_file_can_survive_windows_metadata_handle_denial(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'source.zip';file.write_bytes(b'original source')
            with patch.object(Path,'resolve',side_effect=PermissionError('metadata handle denied')):
                self.assertEqual(resolve_input(file),file.absolute())
                with self.assertRaises(PermissionError):resolve_input(Path(tmp))
            self.assertEqual(file.read_bytes(),b'original source')
