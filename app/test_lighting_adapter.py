import struct,unittest
from lighting_adapter import parse,match_projector_colours,match_or_retain_native

def blob(version,colour=(1,.8,.6)):
 rows=[]
 for side in ['left','right']:
  fields=[(2,struct.pack('<3f',*colour)),(17,struct.pack('<3f',*colour)),(11,('/cars/headlight_projections/led_'+side+'_x.swatchpre\0').encode())];payload=b''.join(bytes([k,len(v)])+v for k,v in fields);length=(8+len(payload)+3)//4*4;rows.append(struct.pack('<II',length,len(fields))+payload+b'\0'*(length-8-len(payload)))
 payload=(b'\0'*8 if version==3 else b'')+b''.join(rows);return b'LDFB'+struct.pack('<III',16+len(payload),version,2)+payload
class LightTests(unittest.TestCase):
 def test_only_projector_rgb_bytes_change(self):
  native=blob(1);out,r=match_projector_colours(blob(3,(.7,.8,1)),native);allowed={i for c in r['changes'] for i in range(c['offset'],c['offset']+12)};self.assertEqual(len(out),len(native));self.assertTrue(all(a==b or i in allowed for i,(a,b) in enumerate(zip(native,out))));self.assertEqual(len(r['changes']),4)
 def test_unknown_version_refused(self):
  bad=bytearray(blob(1));struct.pack_into('<I',bad,8,2)
  with self.assertRaises(ValueError):parse(bad)
 def test_truncated_refused(self):
  with self.assertRaises(ValueError):parse(blob(1)[:-1])
 def test_duplicate_property_refused(self):
  bad=bytearray(blob(1));bad[38]=2
  with self.assertRaises(ValueError):parse(bad)
 def test_nonfinite_colour_refused(self):
  with self.assertRaises(ValueError):match_projector_colours(blob(3,(float('nan'),1,1)),blob(1))
 def test_native_fallback_never_hides_corruption(self):
  with self.assertRaises(ValueError):match_or_retain_native(blob(3),blob(1)[:-1])
 def test_valid_unrepresentable_native_retained(self):
  native=blob(1).replace(b'headlight_projections',b'x'*len(b'headlight_projections'))
  out,report=match_or_retain_native(blob(3),native);self.assertEqual(out,native);self.assertEqual(report['changes'],[]);self.assertIn('RETAINED',report['status'])
if __name__=='__main__':unittest.main()
