import unittest,struct
from native_motion_adapter import patch_positions
class NativeMotionTests(unittest.TestCase):
 def track(self,name='door',offset=4):return dict(Name=name,PositionCurve=dict(FormatName='D3Constant32f',IsConstant=True,IsIdentity=False,SourceControlsSection=0,SourceControlsOffset=offset,Controls=[1,2,3]))
 def test_only_typed_position_changes(self):
  source=b'HEAD'+struct.pack('<3f',1,2,3)+b'ORIENTATION';out,count,unsupported=patch_positions([source],[self.track()],{'door':[4,5,6]})
  self.assertEqual(out[0],b'HEAD'+struct.pack('<3f',4,5,6)+b'ORIENTATION');self.assertEqual(count,1);self.assertEqual(unsupported,[])
 def test_invalid_ranges_and_source_mismatch(self):
  for source,offset in [(bytes(20),4),(bytes(20),-1),(bytes(20),19)]:
   with self.assertRaises(ValueError):patch_positions([source],[self.track(offset=offset)],{'door':[4,5,6]})
 def test_shared_curve_conflict(self):
  source=b'HEAD'+struct.pack('<3f',1,2,3)
  with self.assertRaises(ValueError):patch_positions([source],[self.track(),self.track('other')],{'door':[4,5,6],'other':[7,8,9]})
 def test_nonconstant_is_reported_without_writes(self):
  track=self.track();track['PositionCurve']['FormatName']='D3K16uC16u';source=bytes(20)
  out,count,unsupported=patch_positions([source],[track],{'door':[4,5,6]});self.assertEqual(out,[source]);self.assertEqual(count,0);self.assertEqual(unsupported,['door'])
if __name__=='__main__':unittest.main()
