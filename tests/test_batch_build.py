from contextlib import closing
from pathlib import Path
import json
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from batch_build import run
from roster_plan import MOUNT


class BatchTests(unittest.TestCase):
    def test_failure_preserves_other_jobs_and_target_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); native = root / MOUNT / 'media/stripped/gamedbRC.slt'
            native.parent.mkdir(parents=True)
            with closing(sqlite3.connect(native)) as db, db:
                db.executescript('CREATE TABLE Data_Car(Id INT);INSERT INTO Data_Car VALUES(99);')
            source = root / 'source.sqlite'
            with closing(sqlite3.connect(source)) as db, db:
                db.executescript("CREATE TABLE Data_Car(MediaName TEXT,DisplayName TEXT);"
                                 "INSERT INTO Data_Car VALUES('A','a'),('B','b'),('C','c');")
            original = native.read_bytes(); seen = []
            def prepare(values):
                return dict(module='convert_car', args=['--output', values['output']],
                            package=str(Path(values['output']) / 'package'))
            def execute(module, args, **kwargs):
                cid = int(args[args.index('--car-id') + 1]); seen.append(cid)
                out = Path(args[args.index('--output') + 1]); out.mkdir()
                (out / 'preserved.txt').write_text(str(cid))
                return SimpleNamespace(returncode=int(cid == 101), stdout='bounded log', stderr='')
            values = dict(game=str(root), database=str(source), materials=str(root / 'media/cars/_library/Materials.zip'))
            with patch('batch_build.locate', return_value=root), \
                    patch('batch_build.prepare', side_effect=prepare), \
                    patch('batch_build.localized', return_value='Source name'):
                result = run(values, [root / (n + '.zip') for n in ('A','B','C')], root / 'queue', execute)
            self.assertEqual(seen, [100, 101, 102])
            self.assertEqual([r['status'] for r in result['jobs']],
                             ['BUILT_RUNTIME_UNPROVEN','FAILED','BUILT_RUNTIME_UNPROVEN'])
            self.assertEqual(native.read_bytes(), original)
            self.assertTrue((root / 'queue/job-1/preserved.txt').is_file())
            self.assertTrue((root / 'queue/job-3/preserved.txt').is_file())
            self.assertFalse(result['installationReady'])

    def test_existing_queue_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileExistsError):
                run({}, [], tmp)
