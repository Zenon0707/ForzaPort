import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from surface_mapping import stage


class SurfaceMappingTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.own=self.root/'own';self.own.mkdir();(self.own/'CAR.carbin').write_bytes(b'original')
    def test_validated_scene_published_without_touching_models(self):
        (self.own/'body.modelbin').write_bytes(b'geometry')
        def helper(args,**kw):
            out=Path(args[-1]);out.mkdir();(out/'CAR.carbin').write_bytes(b'flags');(out/'report.json').write_text(json.dumps(dict(status='SOURCE_DIRT_PARTICIPATION_STAGED_RUNTIME_UNPROVEN')))
        with patch('surface_mapping.run_process',side_effect=helper):r=stage('source',self.own,self.root/'out','tool')
        self.assertEqual((self.own/'CAR.carbin').read_bytes(),b'flags');self.assertEqual((self.own/'body.modelbin').read_bytes(),b'geometry');self.assertIn('UNPROVEN',r['status'])
    def test_helper_failure_does_not_publish(self):
        with patch('surface_mapping.run_process',side_effect=ValueError('bad scene')):
            with self.assertRaises(ValueError):stage('source',self.own,self.root/'out','tool')
        self.assertEqual((self.own/'CAR.carbin').read_bytes(),b'original')
    def test_scene_identity_change_is_refused(self):
        def helper(args,**kw):
            out=Path(args[-1]);out.mkdir();(out/'OTHER.carbin').write_bytes(b'flags');(out/'report.json').write_text('{}')
        with patch('surface_mapping.run_process',side_effect=helper):
            with self.assertRaisesRegex(ValueError,'identity'):stage('source',self.own,self.root/'out','tool')
        self.assertEqual((self.own/'CAR.carbin').read_bytes(),b'original')
