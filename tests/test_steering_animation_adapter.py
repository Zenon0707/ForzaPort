import tempfile,unittest,zipfile
from pathlib import Path
from steering_animation_adapter import stage

class SteeringAnimationTests(unittest.TestCase):
 def test_no_standalone_wheel_is_reported_without_writing(self):
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);own=base/'own';own.mkdir();(own/'ZZ_TEST.carbin').touch();archive=base/'source.zip'
   with zipfile.ZipFile(archive,'w') as z:z.writestr('Scene/Interior/Dash/dash.modelbin',b'fixture')
   out=base/'out';r=stage(archive,base/'native.zip',own,out,base/'ModelProbe.dll');self.assertEqual(r['status'],'UNIMPLEMENTED');self.assertFalse(out.exists())
 def test_ambiguous_wheel_stops_before_changes(self):
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);own=base/'own';own.mkdir();(own/'ZZ_TEST.carbin').touch();archive=base/'source.zip'
   with zipfile.ZipFile(archive,'w') as z:
    z.writestr('Scene/Interior/Dash/steeringWheel_a.modelbin',b'a');z.writestr('Other/steeringWheel_a.modelbin',b'b')
   out=base/'out'
   with self.assertRaisesRegex(ValueError,'Ambiguous'):stage(archive,base/'native.zip',own,out,base/'ModelProbe.dll')
   self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()

class WheelPathTests(unittest.TestCase):
 def test_library_and_nonstandard_cabin_paths_remain_exact(self):
  from steering_animation_adapter import source_wheel_path
  own=Path('own');entry='scene/_library/custom/interior/steeringwheel_a.modelbin'
  self.assertEqual(source_wheel_path(own,entry),own/'source_shell'/entry)
  with self.assertRaises(ValueError):source_wheel_path(own,'../steeringwheel_a.modelbin')
