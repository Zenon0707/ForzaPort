import struct,tempfile,unittest,zipfile
from pathlib import Path
from string_table_codec import read,hash16,replace_values
from label_update import validate_locale

def fixture():
 names=['OWN','OTHER'];keys=[hash16(n) for n in names];pool=bytearray();entries=[];np=bytearray();records=[]
 for i,(key,name) in enumerate(zip(keys,names)):
  entries.append((key,len(pool)//2));pool.extend(('Original '+name).encode('utf-16le')+b'\0\0');records.append((key,i,len(np)));np.extend(name.encode()+b'\0')
 entries.sort();entries.append((65535,len(pool)//2));pool.extend(b'\0\0');records.sort()
 chunks=[struct.pack('<II',8+6*len(entries)+len(pool),2)+b''.join(struct.pack('<HI',*r) for r in entries)+pool,struct.pack('<II',8+8*len(records)+len(np),2)+b''.join(struct.pack('<HHI',*r) for r in records)+np,struct.pack('<II',8,0),struct.pack('<IIHH',12,2,*keys)]
 header=bytearray(36);header[:4]=b'LSB2';struct.pack_into('<II',header,12,36,4);pos=36
 for i,c in enumerate(chunks):struct.pack_into('<I',header,20+i*4,pos);pos+=len(c)
 return bytes(header)+b''.join(chunks)
class LabelTests(unittest.TestCase):
 def test_replacement_preserves_other_values_and_ids(self):
  a=read(fixture());b=read(replace_values(fixture(),{'OWN':'RS e-tron GT'}));self.assertEqual(a['names'],b['names']);self.assertEqual(a['values'][hash16('OTHER')],b['values'][hash16('OTHER')]);self.assertEqual(b['values'][hash16('OWN')],'RS e-tron GT')
 def test_unknown_name_refused(self):
  with self.assertRaises(ValueError):replace_values(fixture(),{'UNKNOWN':'x'})
 def test_unrelated_zip_member_change_refused(self):
  with tempfile.TemporaryDirectory() as tmp:
   a=Path(tmp)/'a.zip';b=Path(tmp)/'b.zip'
   for p,value in [(a,b'original'),(b,b'changed')]:
    with zipfile.ZipFile(p,'w') as z:z.writestr('Other.str',value)
   with self.assertRaisesRegex(ValueError,'Unrelated'):validate_locale(a,b,'OWN','x')
if __name__=='__main__':unittest.main()
