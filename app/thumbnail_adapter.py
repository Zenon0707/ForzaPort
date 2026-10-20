"""Resolve native DLC thumbnail buckets and optionally convert an explicit source image archive."""
from process_runner import run_process
from pathlib import Path
import re,zipfile,subprocess,shutil,json

def bucket(reference):
 match=re.search(r'[/\\](RC\d+)[/\\]',reference,re.I)
 if not match:raise ValueError('Unrecognized native thumbnail bucket')
 return match[1].upper()

def copy_native(mount,reference,donor_id,new_id,files):
 mount,files=Path(mount),Path(files);base=bucket(reference);dependencies=[];copied=[]
 for output,suffix in [('RC0',''),('RC0HiRes','HiRes')]:
  for size in ['Big','Small']:
   for name in dict.fromkeys([base+suffix,'RC0'+suffix,base]):
    archive=mount/'media/stripped'/(name+'.zip')
    if not archive.is_file():continue
    with zipfile.ZipFile(archive) as z:
     entry=next((n for n in z.namelist() if n.lower().endswith(f'thumbnail_{donor_id}_{size}.swatchbin'.lower())),None)
     if entry is None:continue
     p=files/'mediapc/stripped'/output/f'Thumbnail_{new_id}_{size}.swatchbin';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(entry));copied.append(p.relative_to(files).as_posix());dependencies.append(archive);break
 return dict(files=copied,dependencies=list(dict.fromkeys(dependencies)),reference='game:\\Media\\Stripped\\RC0\\Thumbnail_'+str(new_id)+'.png')

def source_image(native_archive,native_entry,source_archive,source_id,new_id,files,output,tool,runtime,bucket_name='RC0'):
 if bucket_name not in ['RC0','RC0HiRes']:raise ValueError('Unknown own thumbnail bucket')
 with zipfile.ZipFile(source_archive) as z:
  matches=[n for n in z.namelist() if n.lower().endswith(f'thumbnail_{source_id}_big.swatchbin')]
 if len(matches)!=1:raise ValueError('Source thumbnail missing/ambiguous')
 run_process(['dotnet',str(tool),'--texture-resize',str(native_archive),str(source_archive),str(output),str(runtime),native_entry,matches[0]],check=True)
 report=json.loads((Path(output)/'validation.json').read_text())
 if not all(r['roundtripExact'] for r in report['rows']):raise ValueError('Thumbnail texture roundtrip failed')
 for size in ['Big','Small']:
  target=Path(files)/'mediapc/stripped'/bucket_name/f'Thumbnail_{new_id}_{size}.swatchbin';target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(Path(output)/'converted.swatchbin',target)
 return report|dict(sourceCar=source_id,targetCar=new_id,bucket=bucket_name,limits='Big image also supplies Small alias; no image resampling or source sample upload.')
