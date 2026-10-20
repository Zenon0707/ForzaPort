"""Reusable own-car archive, media aliases and dependency checks."""
from pathlib import Path
import re,zipfile,json

def finalize(files,media,donor):
 files=Path(files);root=files/'mediapc/cars'/media.lower()
 # References inside rewritten UI and auto-derived filenames must resolve too.
 aliases=[]
 for p in list(root.rglob('*')):
  if not p.is_file():continue
  if donor.lower() in p.name.lower():
   target=p.with_name(re.sub(re.escape(donor),media,p.name,flags=re.I))
   if target!=p:
    if target.exists() and target.read_bytes()!=p.read_bytes():raise ValueError('Conflicting media alias: '+str(target))
    if not target.exists():target.write_bytes(p.read_bytes());aliases.append(target.relative_to(root).as_posix())
 # Fail closed if text UI refers to an absent own-car asset.
 missing=[]
 for p in root.rglob('*.xaml'):
  for ref in re.findall(r'game:[/\\]+media[/\\]+cars[/\\]+'+re.escape(media)+r'[/\\]+([^"<>]+)',p.read_text(encoding='utf-8-sig'),flags=re.I):
   rel=ref.replace('\\','/');target=root/rel
   # Native XAML may name .png while the archive stores a swatchbin.
   if not target.exists() and not target.with_suffix('.swatchbin').exists():missing.append(rel)
 if missing:raise ValueError('Missing own UI assets: '+str(missing))
 wheels=[p for p in root.rglob('*.modelbin') if p.name.lower() in ((media+'_wheelLF.modelbin').lower(),(media+'_wheel_LF.modelbin').lower())]
 if not wheels:raise ValueError('Own stock-wheel aliases absent')
 wheel_archive=files/'mediapc/cars/_library/scene/wheels'/(media+'.zip');wheel_archive.parent.mkdir(parents=True,exist_ok=True)
 entries={}
 for p in wheels+[p for p in root.rglob('*.swatchbin') if 'wheel' in p.name.lower() and 'ao' in p.name.lower()]:
  # Wheel-shop AO lookup uses this directory, unlike car-owned stock assets.
  archive_path=('Textures/AO/' if p.suffix.lower()=='.swatchbin' else '')+p.name
  key=archive_path.lower()
  if key in entries and entries[key][0].read_bytes()!=p.read_bytes():raise ValueError('Conflicting wheel archive entry: '+p.name)
  entries.setdefault(key,(p,archive_path))
 with zipfile.ZipFile(wheel_archive,'w',zipfile.ZIP_DEFLATED) as z:
  for p,archive_path in entries.values():z.write(p,archive_path)
 archive=files/'mediapc/cars'/(media+'.zip')
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(root.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(root).as_posix())
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  assert (media+'.carbin').lower() in {n.lower() for n in z.namelist()}
 return dict(archive=str(archive),wheelArchive=str(wheel_archive),mediaAliases=aliases,uiMissing=missing)
