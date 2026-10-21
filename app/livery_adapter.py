"""Normalize verified unsigned BC4 body atlases; withhold unknown layouts/glass."""
from process_runner import run_process
from pathlib import Path
import struct,xml.etree.ElementTree as ET,json,subprocess,zipfile,shutil,math
FACES=('front','back','left','right','top','wing')

def normalize_dds(data):
 if len(data)<148 or data[:4]!=b'DDS ' or data[84:88]!=b'DX10':raise ValueError('DX10 DDS required')
 height,width=struct.unpack_from('<II',data,12)
 fmt,dimension,misc,array,misc2=struct.unpack_from('<5I',data,128)
 if fmt!=80 or dimension!=3 or array!=1 or misc!=0:raise ValueError('Single 2D unsigned BC4 texture required')
 if struct.unpack_from('<I',data,28)[0] not in (0,1):raise ValueError('Mipmapped atlas needs a separate adapter')
 if (width,height) not in ((1024,1024),(2048,1024)):raise ValueError('Unsupported atlas dimensions')
 pitch=width//4*8
 if len(data)!=148+pitch*(height//4):raise ValueError('DDS payload length differs')
 if width==1024:return data,0
 # Check decoded BC4 samples in the discarded half, including all endpoint modes.
 for y in range(height//4):
  row=data[148+y*pitch:148+(y+1)*pitch]
  for x in range(pitch//2,pitch,8):
   a,b=row[x:x+2];palette=[a,b]
   if a>b:palette += [((7-i)*a+i*b)//7 for i in range(1,7)]
   else:palette += [((5-i)*a+i*b)//5 for i in range(1,5)]+[0,255]
   indices=int.from_bytes(row[x+2:x+8],'little')
   if any(palette[(indices>>(3*i))&7]!=0 for i in range(16)):raise ValueError('Discarded atlas half contains paint data')
 payload=b''.join(data[148+y*pitch:148+y*pitch+pitch//2] for y in range(height//4))
 header=bytearray(data[:148]);struct.pack_into('<I',header,16,1024);struct.pack_into('<I',header,20,len(payload))
 return bytes(header)+payload,512

def normalize_xml(data,translation):
 tree=ET.fromstring(data);seen=set()
 for child in list(tree):
  face=child.tag.lower()
  if face.startswith('glass_'):tree.remove(child);continue
  if face not in FACES or face in seen:raise ValueError('Unknown/duplicate projector face: '+face)
  seen.add(face)
  if child.attrib.get('valid','true').casefold() in ('false','0'):continue
  for key in ('xorigin','left','right'):
   value=float(child.attrib[key])
   if not math.isfinite(value):raise ValueError('Nonfinite projector coordinate')
   child.set(key,format(value+translation,'.6f'))
 if seen!=set(FACES):raise ValueError('All six body projectors required')
 return ET.tostring(tree,encoding='utf-8',xml_declaration=True)

def stage(source,native,own,output,tool,runtime):
 source,native,own,output,tool,runtime=map(Path,(source,native,own,output,tool,runtime))
 output.mkdir(parents=True,exist_ok=False);translations=[];rows=[]
 with zipfile.ZipFile(source) as z:
  source_entries={n.lower():n for n in z.namelist()};xml=z.read(source_entries['liverymasks/masks.xml'])
 projectors={c.tag.lower():c for c in ET.fromstring(xml)}
 source_template=source_entries.get('liverymasks/front.swatchbin')
 if not source_template:raise ValueError('Source livery layout has no front template')
 with zipfile.ZipFile(native) as z:native_entries={n.lower():n for n in z.namelist()}
 fallback=native_entries.get('liverymasks/front.swatchbin')
 if not fallback:raise ValueError('Native livery tiling template missing')
 for face in FACES:
  entry='LiveryMasks/'+face+'.swatchbin';dds=output/(face+'.dds')
  original=source_entries.get(entry.lower());template_source=original or source_template
  disabled=projectors.get(face) is not None and projectors[face].attrib.get('valid','true').casefold() in ('false','0')
  if original is None and not disabled:raise ValueError('Active source projector atlas missing: '+face)
  run_process(['dotnet',str(tool),'--pc-texture-dds',str(source),template_source,str(dds)],check=True,capture_output=True)
  normalized,shift=normalize_dds(dds.read_bytes())
  if original is None:normalized=normalized[:148]+bytes(len(normalized)-148)
  translations.append(shift);dds.write_bytes(normalized)
  pc=output/(face+'.zip');check=output/face
  run_process(['dotnet',str(tool),'--pc-texture-from-dds',str(source),template_source,str(dds),str(pc)],check=True,capture_output=True)
  template=native_entries.get(entry.lower(),fallback)
  run_process(['dotnet',str(tool),'--texture-resize',str(native),str(pc),str(check),str(runtime),template,template_source],check=True,capture_output=True)
  proof=json.loads((check/'validation.json').read_text())
  if (proof['width'],proof['height'])!=(1024,1024) or not proof['rows'] or not all(r['roundtripExact'] for r in proof['rows']):raise ValueError('Native texture roundtrip failed')
  rows.append(dict(face=face,shift=shift,nativeTilingTemplate=template,compressedBodyBlocksPreserved=True,nativeRoundtripExact=True,sourceMaskMissing=original is None,disabled=disabled))
 if len(set(translations))!=1:raise ValueError('Inconsistent projector atlas dimensions')
 xml=normalize_xml(xml,translations[0])
 for face in FACES:
  dest=own/'LiveryMasks'/(face+'.swatchbin');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(output/face/'converted.swatchbin',dest)
 (own/'LiveryMasks/Masks.xml').write_bytes(xml)
 return dict(status='ADAPTED_RUNTIME_UNVERIFIED',masks=rows,limits=['Body masks only; glass vinyl withheld','Does not establish source paint UV or dirt compatibility for a new model'])
