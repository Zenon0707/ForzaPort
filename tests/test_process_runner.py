import unittest,subprocess
from unittest.mock import patch
from process_runner import run_process
class HiddenProcessTests(unittest.TestCase):
 def test_windows_flags_preserved_and_console_hidden(self):
  with patch('process_runner.os.name','nt'),patch.object(subprocess,'CREATE_NO_WINDOW',0x08000000,create=True),patch('process_runner.subprocess.run',return_value=subprocess.CompletedProcess(['dotnet'],0,'ok',''))as launch:
   r=run_process(['dotnet','--version'],capture_output=True,creationflags=0x20)
  self.assertEqual(launch.call_args.kwargs['creationflags'],0x08000000|0x20);self.assertEqual(r.stdout,'ok')
 def test_check_failures_still_propagate(self):
  with patch('process_runner.subprocess.run',side_effect=subprocess.CalledProcessError(2,['dotnet'])):
   with self.assertRaises(subprocess.CalledProcessError):run_process(['dotnet'],check=True)
