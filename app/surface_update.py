"""Build a sealed delta asset update from a provenance-checked surface repair."""
from pathlib import Path
import argparse,json,shutil,tempfile
from install_package import sha
from asset_package import finalize
from roster_plan import locate,MOUNT

def build(game,media,cid,source_media,donor,repairs,output):

 import re
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid media identity')
 root=locate(game);mount=root/MOUNT;own=mount/'mediapc/cars'/media.lower();repairs=Path(repairs).resolve();out=Path(output).resolve()
 if out.exists():raise FileExistsError(out)
 report=json.loads((repairs/'surface-report.json').read_text());scene=own/(media+'.carbin')
 if sha(scene)!=report['inputSceneSHA256']:raise ValueError('Scene changed after surface repair')
 for r in report['models']:
  p=(own/'source_shell'/r['model']).resolve()
  if not p.is_relative_to(own.resolve()) or sha(p)!=r['inputSHA256']:raise ValueError('Model changed after surface repair')
 import sqlite3
 from contextlib import closing
 db=mount/'mediapc/stripped/gamedbRC.slt'
 with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
  if c.execute('select MediaName from Data_Car where Id=?',(cid,)).fetchone()!=(media,):raise ValueError('Installed identity differs')
 baseline=sha(db);out.mkdir(parents=True);package=out/'package';files=package/'files';files.mkdir(parents=True)
 with tempfile.TemporaryDirectory(prefix='surface-build-',dir=out) as tmp:
  work=Path(tmp);workown=work/'mediapc/cars'/media.lower();shutil.copytree(own,workown)
  for p in repairs.rglob('*'):
   if not p.is_file() or p.suffix.lower() not in ['.carbin','.modelbin']:continue
   rel=p.relative_to(repairs);dest=(workown/rel).resolve()
   if not dest.is_relative_to(workown.resolve()):raise ValueError('Repair escapes own folder')
   if not (own/rel).is_file():raise ValueError('Surface repair cannot add models')
   dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
  finalize(work,media,donor)
  rows=[];targets=[]
  for p in sorted(work.rglob('*')):
   if not p.is_file():continue
   rel=p.relative_to(work);old=sha(mount/rel);new=sha(p)
   if old==new:continue
   dest=files/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);rows.append(dict(path=rel.as_posix(),sha256=new,size=p.stat().st_size));targets.append(dict(path=rel.as_posix(),sha256=old))
 if not rows:raise ValueError('No surface changes')
 meta=dict(version='0.9.1',operation='update-assets',newMedia=media,newCarId=cid,sourceCar=dict(mediaName=source_media),donorMedia=donor,baselineDatabaseSHA256=baseline,baselineTargets=targets,dependencyFiles=[dict(path=scene.relative_to(mount).as_posix(),sha256=sha(scene)),dict(path='media/cars/'+donor+'.zip',sha256=sha(mount/'media/cars'/(donor+'.zip')))],limitations=['Paint assignment/surface update; geometry and electric/drivetrain database unchanged.','Named secondary body paint merged into primary; independent secondary editing intentionally removed.','Rendering and LOD behavior require player verification.'])
 (package/'package.json').write_text(json.dumps(meta,indent=2));(package/'payload.json').write_text(json.dumps(rows,indent=2));shutil.copy2(repairs/'surface-report.json',out/'surface-report.json')
 if sha(db)!=baseline:raise ValueError('Database changed during staging')
 for r in targets:
  if sha(mount/r['path'])!=r['sha256']:raise ValueError('Destination changed during staging')
 return package
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['game','media','source-media','donor','repairs','output']:p.add_argument('--'+key,required=True)
 p.add_argument('--car-id',type=int,required=True);a=p.parse_args();print(build(a.game,a.media,a.car_id,a.source_media,a.donor,a.repairs,a.output))
