"""Stage a rigid model revision for an installed source identity. No new DB rows or live writes."""
from pathlib import Path
from contextlib import closing
import argparse, hashlib, json, shutil, sqlite3, subprocess, sys
from asset_package import finalize
from install_package import sha

def build(a):
 root=a.test_root.resolve();out=a.output.resolve()
 if out.exists():raise FileExistsError('Use a fresh output directory')
 mount=root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount';db=mount/'mediapc/stripped/gamedbRC.slt'
 source=a.source_zip.stem
 registry=json.loads((root/'_forzaport-imports.json').read_text())
 entry=registry.get('imports',{}).get(source)
 if not entry:raise ValueError('Source must already have a registered import')
 media=entry['mediaName'];cid=entry['carId']
 if not __import__('re').fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid registered media')
 with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
  if c.execute('select MediaName from Data_Car where Id=?',(cid,)).fetchone()!=(media,):raise ValueError('Stale import registry')
 own=mount/'mediapc/cars'/media.lower();carbin=own/(media+'.carbin')
 if not carbin.is_file():raise FileNotFoundError('Installed scene missing')
 baseline=sha(db)
 initial={p.relative_to(mount).as_posix():sha(p) for p in own.rglob('*') if p.is_file()}
 for rel in ('mediapc/cars/'+media+'.zip','mediapc/cars/_library/scene/wheels/'+media+'.zip'):initial[rel]=sha(mount/rel)
 # Resolve the immutable native baseline from the original installed build's metadata.
 donor=a.donor_media
 native=mount/'media/cars'/(donor+'.zip')
 if not native.is_file():raise FileNotFoundError('Native baseline missing')
 out.mkdir(parents=True);package=out/'package';files=package/'files';target=files/'mediapc/cars'/media.lower()
 shutil.copytree(own,target)
 tool=Path(__file__).parent/'tool/ModelProbe.dll';shell=out/'assembly'
 subprocess.run(['dotnet',str(tool),'--stage-rigid-assembly' if a.source_cabin else '--stage-rigid-shell',str(carbin),str(a.source_zip.resolve()),str(a.rigid_manifest.resolve()),str(shell)],check=True)
 shutil.copytree(shell/'source_shell',target/'source_shell',dirs_exist_ok=True)
 shutil.copy2(shell/(media+'.carbin'),target/(media+'.carbin'))
 finalize(files,media,donor)
 rows=[dict(path=p.relative_to(files).as_posix(),size=p.stat().st_size,sha256=sha(p)) for p in sorted(files.rglob('*')) if p.is_file()]
 snapshots=[dict(path=r['path'],sha256=initial.get(r['path'])) for r in rows]
 for rel,digest in initial.items():
  if sha(mount/rel)!=digest:raise RuntimeError('Live asset changed during build: '+rel)
 for r in snapshots:
  if sha(mount/r['path'])!=r['sha256']:raise RuntimeError('Update destination appeared or changed during build: '+r['path'])
 if sha(db)!=baseline:raise RuntimeError('Database changed during build')
 meta=dict(version='0.8.2',operation='update-assets',newMedia=media,newCarId=cid,sourceCar=dict(mediaName=source),baselineDatabaseSHA256=baseline,baselineTargets=snapshots,dependencyFiles=[dict(path=carbin.relative_to(mount).as_posix(),sha256=sha(carbin)),dict(path=native.relative_to(mount).as_posix(),sha256=sha(native))],limitations=['Static rigid assembly; source cabin is nonanimated when enabled','Donor running gear, physics, audio, cameras and animation retained','Source roof rendering and runtime LOD transitions require game verification'])
 (package/'package.json').write_text(json.dumps(meta,indent=2));(package/'payload.json').write_text(json.dumps(rows,indent=2))
 subprocess.run([sys.executable,str(Path(__file__).with_name('install_package.py')),'verify','--package',str(package),'--test-root',str(root)],check=True)
 print('Staged existing car '+str(cid)+'; no new car, database or live files written: '+str(package))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('test-root','source-zip','rigid-manifest','output'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--donor-media',required=True);p.add_argument('--source-cabin',action='store_true')
 build(p.parse_args())
