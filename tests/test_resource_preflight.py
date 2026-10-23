import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from resource_preflight import check


class PreflightTests(unittest.TestCase):
    def test_old_helper_refused_before_conversion(self):
        with tempfile.TemporaryDirectory() as tmp:
            tool=Path(tmp)/'ModelProbe.dll';tool.write_bytes(b'fixture')
            def execute(args, **kwargs):
                return SimpleNamespace(returncode=0, stdout='Microsoft.NETCore.App 8.0.1 [path]' if '--list-runtimes' in args else '{}')
            with patch('resource_preflight.shutil.which',return_value='dotnet'), patch('resource_preflight.run_process',side_effect=execute):
                with self.assertRaisesRegex(ValueError,'too old'):check(tool)

    def test_missing_runtime_and_steering_dependencies_are_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            tool=Path(tmp)/'ModelProbe.dll';tool.write_bytes(b'fixture')
            def execute(args, **kwargs):
                return SimpleNamespace(returncode=0,stdout='Microsoft.NETCore.App 8.0.1 [path]' if '--list-runtimes' in args else json.dumps(dict(schemaVersion=1,automaticParts=True,sourceStockWheels=True,driverHipsTranslation=True,bodyKitGraph=True,bodyKitStockAlias=True,sourceAoAlpha=True,sourceAoScalar=True,sourceUvChannels=True,sourceSurfaceParticipation=True,nativeAnalogGauges=True,nativeDigitalGauges=True,completeVisualSelections=True,automaticLampMaterials=True)))
            with patch('resource_preflight.shutil.which',return_value='dotnet'), patch('resource_preflight.run_process',side_effect=execute):
                with self.assertRaisesRegex(ValueError,'granny'):check(tool)
                tool.with_name('granny2_x64.dll').write_bytes(b'fixture')
                with self.assertRaisesRegex(ValueError,'Texture runtime'):check(tool,tmp)
                for n in ('kernelx.dll','xg_x.dll'):(Path(tmp)/n).write_bytes(b'fixture')
                self.assertEqual(check(tool,tmp)['status'],'LOCAL_RESOURCES_READY')

    def test_first_run_reports_missing_paths_before_tool_execution(self):
        from resource_preflight import check_setup
        with patch('resource_preflight.run_process') as run:
            with self.assertRaisesRegex(ValueError,'game folder'):check_setup({})
            run.assert_not_called()

    def test_first_run_rejects_unreadable_source_and_checks_native_schema(self):
        from resource_preflight import check_setup
        from roster_plan import MOUNT
        import sqlite3
        from contextlib import closing
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);native=root/MOUNT/'media/stripped/gamedbRC.slt';native.parent.mkdir(parents=True);(root/'azimuth.exe').write_bytes(b'fixture')
            with closing(sqlite3.connect(native)) as db:db.execute('CREATE TABLE Data_Car(Id INT,MediaName TEXT,Year INT)')
            source=root/'bad.sqlite';source.write_bytes(b'encrypted')
            with self.assertRaisesRegex(ValueError,'decryption'):check_setup(dict(game=str(root),database=str(source)))
            source.unlink()
            with closing(sqlite3.connect(source)) as db:db.execute('CREATE TABLE Data_Car(Id INT,MediaName TEXT)')
            with self.assertRaisesRegex(ValueError,'Materials.zip'):check_setup(dict(game=str(root),database=str(source)))
