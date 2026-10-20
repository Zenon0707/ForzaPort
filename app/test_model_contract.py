import struct,unittest
from model_contract import validate_model


def bundle(tags,declared):
 chunks=[(t,struct.pack('<4H',*declared) if t==b'Modl' else b'\0') for t in tags];offset=16+24*len(chunks);head=bytearray(struct.pack('<4sHHII',b'burG',1,len(chunks),offset,0));body=bytearray()
 for tag,data in chunks:
  head.extend(struct.pack('<4sBBHIIII',tag[::-1],1,0,0,0,offset+len(body),len(data),len(data)));body.extend(data)
 return bytes(head+body)


class ModelContractTests(unittest.TestCase):
 def test_skin_buffer_removal_requires_count_update(self):
  tags=[b'Modl',b'Mesh',b'IndB',b'VerB',b'MatI',b'VLay'];bad=bundle(tags,(1,4,1,1))
  with self.assertRaisesRegex(ValueError,'header counts'):validate_model(bad)
  self.assertEqual(validate_model(bundle(tags,(1,2,1,1)))['counts'],(1,2,1,1))
 def test_skin_and_morph_are_counted(self):
  tags=[b'Modl',b'Mesh',b'IndB',b'VerB',b'Skin',b'MBuf',b'VLay'];validate_model(bundle(tags,(1,4,1,0)))
 def test_layout_count_mismatch_rejected(self):
  with self.assertRaisesRegex(ValueError,'header counts'):validate_model(bundle([b'Modl',b'VLay'],(0,0,0,0)))
 def test_truncated_bundle_rejected(self):
  with self.assertRaises(ValueError):validate_model(bundle([b'Modl'],(0,0,0,0))[:-1])
 def test_skeleton_only_model_allowed(self):validate_model(bundle([b'Skel'],(0,0,0,0)))


if __name__=='__main__':unittest.main()
