import unittest,base64
from granny_bind_adapter import patch_sections
class BindTests(unittest.TestCase):
 def row(self):return dict(section=0,localOffset=0,inverseOffset=80,localBytes=base64.b64encode(bytes([1])*68).decode(),inverseBytes='')
 def test_only_typed_range_changed(self):
  original=bytes(160);result,count=patch_sections([original],{'bones':[self.row()]});self.assertEqual(count,1);self.assertEqual(result[0][68:],original[68:]);self.assertEqual(original,bytes(160))
 def test_duplicate_writes_refused(self):
  with self.assertRaisesRegex(ValueError,'Overlapping'):patch_sections([bytes(160)],{'bones':[self.row(),self.row()]})
 def test_bounds_refused(self):
  r=self.row();r['localOffset']=100
  with self.assertRaises(ValueError):patch_sections([bytes(160)],{'bones':[r]})
 def test_wrong_size_refused(self):
  r=self.row();r['localBytes']=base64.b64encode(bytes(4)).decode()
  with self.assertRaises(ValueError):patch_sections([bytes(160)],{'bones':[r]})
