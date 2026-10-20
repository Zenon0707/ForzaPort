"""Native model header counts must describe the buffers actually present."""
from collections import Counter
import struct
import zipfile


def validate_model(data,label='modelbin'):
 if len(data)<16 or data[:4]!=b'burG':raise ValueError('Invalid model bundle: '+label)
 count=struct.unpack_from('<H',data,6)[0];table_end=16+count*24
 if table_end>len(data):raise ValueError('Truncated model table: '+label)
 tags=Counter();headers=[]
 for i in range(count):
  at=16+i*24;tag=data[at:at+4][::-1];offset,size=struct.unpack_from('<II',data,at+12)
  if offset+size>len(data) or (size and offset<table_end):raise ValueError('Invalid model blob bounds: '+label)
  tags[tag]+=1
  if tag==b'Modl':
   if size<8:raise ValueError('Truncated model counts: '+label)
   headers.append(struct.unpack_from('<4H',data,offset))
 expected=(tags[b'Mesh'],sum(tags[t] for t in (b'VerB',b'IndB',b'MBuf',b'Skin')),tags[b'VLay'],tags[b'MatI'])
 if tags[b'Mesh'] and len(headers)!=1:raise ValueError('Model count header missing/ambiguous: '+label)
 for actual in headers:
  if actual!=expected:raise ValueError('Model header counts differ from actual mesh/buffer/layout/material blobs: '+label+f' declared={actual}, actual={expected}')
 return dict(headers=len(headers),counts=expected)


def validate_payload_model(path):
 if path.suffix.lower()=='.modelbin':validate_model(path.read_bytes(),path.name)
 elif path.suffix.lower()=='.zip':
  with zipfile.ZipFile(path) as z:
   for entry in z.infolist():
    if entry.filename.lower().endswith('.modelbin'):validate_model(z.read(entry),path.name+'/'+entry.filename)
