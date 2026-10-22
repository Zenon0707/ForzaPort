from pathlib import Path
import subprocess,unittest
from unittest.mock import Mock
from visual_model_conversion import convert

class VisualModelConversionTests(unittest.TestCase):
 def test_visual_models_use_automatic_adapter_and_geometry_verification(self):
  run=Mock();output=Path('fixture-output');result=convert(run,'source.zip','native.zip','scene/exterior/attachment.modelbin',output)
  self.assertEqual(run.call_args_list[0].args,('--automatic-part-probe','source.zip','native.zip','scene/exterior/attachment.modelbin',output))
  self.assertEqual(run.call_args_list[1].args,('--verify-part-geometry','source.zip','scene/exterior/attachment.modelbin',output/'attachment.modelbin',output/'geometry.json'))
  self.assertEqual(result,output/'attachment.modelbin')
 def test_adapter_failure_is_not_hidden_or_retried_as_unvalidated_rigid_geometry(self):
  run=Mock(side_effect=subprocess.CalledProcessError(1,['helper']))
  with self.assertRaises(subprocess.CalledProcessError):convert(run,'s','n','model.modelbin','out')
  self.assertEqual(run.call_count,1)
 def test_geometry_failure_prevents_success(self):
  run=Mock(side_effect=[None,subprocess.CalledProcessError(1,['verify'])])
  with self.assertRaises(subprocess.CalledProcessError):convert(run,'s','n','model.modelbin','out')
