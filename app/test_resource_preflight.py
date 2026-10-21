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
                return SimpleNamespace(returncode=0,stdout='Microsoft.NETCore.App 8.0.1 [path]' if '--list-runtimes' in args else json.dumps(dict(schemaVersion=1,automaticParts=True,sourceStockWheels=True,driverHipsTranslation=True)))
            with patch('resource_preflight.shutil.which',return_value='dotnet'), patch('resource_preflight.run_process',side_effect=execute):
                with self.assertRaisesRegex(ValueError,'granny'):check(tool)
                tool.with_name('granny2_x64.dll').write_bytes(b'fixture')
                with self.assertRaisesRegex(ValueError,'Texture runtime'):check(tool,tmp)
                for n in ('kernelx.dll','xg_x.dll'):(Path(tmp)/n).write_bytes(b'fixture')
                self.assertEqual(check(tool,tmp)['status'],'LOCAL_RESOURCES_READY')
