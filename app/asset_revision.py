"""Seal an own-car revision against explicit input hashes; no live installation."""
from pathlib import Path
from contextlib import closing
import json,shutil,sqlite3,tempfile,re
from roster_plan import locate,MOUNT
from install_package import sha
from asset_package import finalize

def build(game,media,cid,donor,revision,output):
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid media')
 root=locate(game);mount=root/MOUNT;own=mount/'mediapc/cars'/media.lower();revision=Path(revision).resolve();out=Path(output).resolve()
 if out.exists():raise FileExistsError(out)
 scene=own/(media+'.carbin');db=mount/'mediapc/stripped/gamedbRC.slt';native=mount/'media/cars'/(donor+'.zip')
 if not own.is_dir() or not native.is_file():raise ValueError('Installed own car or native donor missing')
 external={str(p):sha(p) for p in [db,native,mount/'mediapc/cars'/(media+'.zip'),mount/'mediapc/cars/_library/scene/wheels'/(media+'.zip')]}
 with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
  if conn.execute('SELECT MediaName FROM Data_Car WHERE Id=?',(cid,)).fetchone()!=(media,):raise ValueError('Installed identity differs')
 report=json.loads((revision/'revision.json').read_text(encoding='utf-8'));inputs=report['inputs'];seen=set()
 for row in inputs:
  rel=Path(row['path']);key=rel.as_posix().lower();target=(own/rel).resolve()
  if key in seen or rel.is_absolute() or ':' in key or '..' in rel.parts or not target.is_relative_to(own.resolve()):raise ValueError('Unsafe or duplicate revision input')
  seen.add(key)
  if sha(target)!=row['sha256']:raise ValueError('Revision input changed: '+key)
 if (media+'.carbin').lower() not in seen:raise ValueError('Explicit scene baseline required')
 assets=[]
 for p in revision.rglob('*'):
  if p.is_symlink():raise ValueError('Revision symlinks refused')
  if not p.is_file() or p.suffix.lower() not in ('.carbin','.modelbin','.swatchbin','.gr2','.xml'):continue
  rel=p.relative_to(revision);key=rel.as_posix().lower()
  if key not in seen:raise ValueError('Revision asset lacks baseline proof: '+key)
  if not (own/rel).exists() and not ((key.startswith('cockpit_detail/') or key.startswith('source_shell/')) and p.suffix.lower()=='.modelbin' or key.startswith('source_textures/') and p.suffix.lower()=='.swatchbin'):raise ValueError('Unsupported new revision asset')
  if p.suffix.lower()=='.xml':
   if key!='locators.xml' or not (own/rel).is_file():raise ValueError('Unsupported XML revision')
   from cabin_locators import validate_revision
   validate_revision((own/rel).read_bytes().decode('utf-8-sig'),p.read_bytes().decode('utf-8-sig'))
  assets.append((p,rel))
 if not assets:raise ValueError('No revision assets')
 baseline=sha(db);out.mkdir(parents=True);package=out/'package';files=package/'files';files.mkdir(parents=True)
 with tempfile.TemporaryDirectory(prefix='asset-revision-',dir=out) as tmp:
  work=Path(tmp);target=work/'mediapc/cars'/media.lower();shutil.copytree(own,target)
  for p,rel in assets:
   dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
  finalize(work,media,donor);rows=[];snapshots=[]
  for p in sorted(work.rglob('*')):
   if not p.is_file():continue
   rel=p.relative_to(work);old=sha(mount/rel);new=sha(p)
   if old==new:continue
   dest=files/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);rows.append(dict(path=rel.as_posix(),sha256=new,size=p.stat().st_size));snapshots.append(dict(path=rel.as_posix(),sha256=old))
 if not rows:raise ValueError('No asset changes')
 if any(sha(Path(p))!=digest for p,digest in external.items()) or any(sha(own/r['path'])!=r['sha256'] for r in inputs):raise ValueError('Target changed during staging')
 native=mount/'media/cars'/(donor+'.zip')
 meta=dict(version='0.9.2',operation='update-assets',newMedia=media,newCarId=cid,donorMedia=donor,baselineDatabaseSHA256=baseline,baselineTargets=snapshots,dependencyFiles=[dict(path=scene.relative_to(mount).as_posix(),sha256=sha(scene)),dict(path=native.relative_to(mount).as_posix(),sha256=sha(native))],limitations=report['limitations'])
 (package/'package.json').write_text(json.dumps(meta,indent=2),encoding='utf-8');(package/'payload.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');return package
