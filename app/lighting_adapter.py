"""Bounded LDFB v1/v3 projector-colour adapter; preserves native topology and textures."""
import struct,math,re

def parse(data):
 if len(data)<16 or data[:4]!=b'LDFB':raise ValueError('Unsupported light-preset magic')
 size,version,count=struct.unpack_from('<III',data,4)
 if size!=len(data) or version not in (1,3) or not 1<=count<=256:raise ValueError('Unsupported light-preset layout')
 at=16+(4*count if version==3 else 0);rows=[]
 if at>len(data):raise ValueError('Preset catalog truncated')
 for _ in range(count):
  if at+8>len(data):raise ValueError('Preset header truncated')
  length,n=struct.unpack_from('<II',data,at);end=at+length;pos=at+8;fields={}
  if length<8 or length%4 or end>len(data) or n>256:raise ValueError('Preset bounds')
  for _ in range(n):
   if pos+2>end:raise ValueError('Property header bounds')
   key,width=data[pos],data[pos+1];pos+=2
   if key in fields or pos+width>end:raise ValueError('Duplicate/out-of-bounds property')
   fields[key]=dict(offset=pos,data=data[pos:pos+width]);pos+=width
  if end-pos>3 or any(data[pos:end]):raise ValueError('Unrecognized preset padding')
  rows.append(fields);at=end
 if at!=len(data):raise ValueError('Unexpected preset trailer')
 return rows

def side(fields):
 path=fields.get(11,{}).get('data',b'').lower()
 if b'headlight_projections' not in path:return None
 left=b'left' in path or b'_l_' in path;right=b'right' in path or b'_r_' in path
 if left==right:raise ValueError('Ambiguous projector side')
 return 'left' if left else 'right'

def match_projector_colours(source,native):
 src=parse(source);dst=parse(native);palette={};changes=[];result=bytearray(native)
 for row in src:
  s=side(row)
  if s is None:continue
  for key in [2,17]:
   raw=row.get(key,{}).get('data',b'')
   if len(raw)!=12:raise ValueError('Source projector colour missing')
   rgb=struct.unpack('<3f',raw)
   if not all(math.isfinite(x) and 0<=x<=32 for x in rgb):raise ValueError('Invalid projector colour')
   palette.setdefault((s,key),set()).add(raw)
 if len(palette)!=4 or any(len(v)!=1 for v in palette.values()):raise ValueError('Source projector modes have ambiguous colours')
 for index,row in enumerate(dst):
  s=side(row)
  if s is None:continue
  for key in [2,17]:
   field=row.get(key)
   if not field or len(field['data'])!=12:raise ValueError('Native projector colour missing')
   raw=next(iter(palette[(s,key)]));offset=field['offset'];result[offset:offset+12]=raw;changes.append(dict(preset=index,side=s,property=key,offset=offset,before=list(struct.unpack('<3f',field['data'])),after=list(struct.unpack('<3f',raw))))
 if not changes:raise ValueError('Native projection profile not found')
 parse(result)
 allowed={i for r in changes for i in range(r['offset'],r['offset']+12)}
 if any(a!=b and i not in allowed for i,(a,b) in enumerate(zip(native,result))):raise ValueError('Unexpected preset modification')
 return bytes(result),dict(status='SOURCE_PROJECTOR_RGB_NATIVE_BEAM_PROFILE_RUNTIME_UNVERIFIED',changes=changes,limits=['Native beam shape/textures, intensity, projector positions and Lights.bin retained.','Only uniform per-side projector colours and LDFB versions 1/3 supported.'])


def match_or_retain_native(source,native):
 """Unrepresentable valid profiles retain native beams; malformed input still fails."""
 try:return match_projector_colours(source,native)
 except ValueError as error:
  allowed={'Native projector colour missing','Native projection profile not found','Source projector colour missing','Source projector modes have ambiguous colours'}
  if str(error) not in allowed:raise
  return native,dict(status='NATIVE_BEAM_PROFILE_RETAINED_UNSUPPORTED_SOURCE_MATCH',changes=[],reason=str(error),limits=['Projected beam RGB was not translated. Native beam positions, shape and colours retained.'])
