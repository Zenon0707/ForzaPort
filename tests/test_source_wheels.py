import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from source_wheels import STATUS, audit, entries, role, select, stage


class SourceWheelTests(unittest.TestCase):
    def test_structural_roles_not_vehicle_names(self):
        self.assertEqual(role('renamed_WHEEL_LR.modelbin'), 'LR')
        self.assertIsNone(role('steeringwheel_a.modelbin'))
        self.assertEqual(select({'RF': 'source'}, 'LF'), 'source')

    def test_multiple_authored_variants_cannot_be_collapsed(self):
        with self.assertRaisesRegex(ValueError, 'Missing'):
            select({'LF': 'front-left', 'RR': 'rear-right'}, 'LR')
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            entries(['a_wheelLF.modelbin', 'b_wheel_LF.modelbin'])

    def fixture(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        root = Path(tmp.name); own = root / 'own'; own.mkdir()
        source, native = root / 'unfamiliar.zip', root / 'foundation.zip'
        for file in (source, native):
            with zipfile.ZipFile(file, 'w') as archive:
                archive.writestr('scene/rim_WheelLF.modelbin', b'source')
        for name in ('NEW_wheelLF.modelbin', 'DONOR_wheel_LF.modelbin'):
            (own / name).write_bytes(b'native wheel')
        return root, own, source, native

    def converter(self, args, **kwargs):
        folder = Path(args[-1]); folder.mkdir()
        (folder / 'wheel.modelbin').write_bytes(b'converted source geometry')
        (folder / 'wheel-conversion.json').write_text(json.dumps(dict(
            status=STATUS, geometryVerified=True, sourceDraws=33, outputDraws=33)))
        (folder / 'geometry.json').write_text(json.dumps(dict(status='pass', checkedCorners=200)))

    def test_fresh_stage_converts_without_private_cache_and_audits_all_aliases(self):
        root, own, source, native = self.fixture()
        with patch('source_wheels.run_process', side_effect=self.converter) as run:
            report = stage(source, native, own, root / 'out', root / 'ModelProbe.dll')
        self.assertEqual(run.call_count, 1)
        self.assertIn('--convert-source-wheel', run.call_args.args[0])
        self.assertFalse(report['recipeRequired'])
        audit(report, own)
        (own / 'NEW_wheelLF.modelbin').write_bytes(b'donor geometry')
        with self.assertRaisesRegex(ValueError, 'regressed'):
            audit(report, own)

    def test_failed_conversion_preserves_all_staged_aliases(self):
        root, own, source, native = self.fixture()
        with patch('source_wheels.run_process', side_effect=RuntimeError('unsupported skin')):
            with self.assertRaises(RuntimeError):
                stage(source, native, own, root / 'out', root / 'tool')
        self.assertEqual({p.read_bytes() for p in own.iterdir()}, {b'native wheel'})

    def test_missing_alias_and_mesh_loss_are_rejected(self):
        root, own, source, native = self.fixture()
        with patch('source_wheels.run_process', side_effect=self.converter):
            report = stage(source, native, own, root / 'out', root / 'tool')
        report['files'][0]['outputDraws'] -= 1
        with self.assertRaisesRegex(ValueError, 'completeness'):
            audit(report, own)
        report['files'][0]['outputDraws'] += 1
        (own / 'EXTRA_wheelLF.modelbin').write_bytes(b'donor')
        with self.assertRaisesRegex(ValueError, 'alias'):
            audit(report, own)

    def test_normal_build_uses_source_converter_not_repair_cache(self):
        import ast
        tree = ast.parse((Path(__file__).resolve().parents[1]/'app/convert_car.py').read_text(encoding='utf-8'))
        imports = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertIn('source_wheels', imports)
        self.assertNotIn('wheel_recipe_cache', imports)


if __name__ == '__main__':
    unittest.main()
