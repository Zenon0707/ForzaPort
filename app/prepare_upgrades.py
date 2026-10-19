"""Build a sealed, reversible mechanical-calibration update for installed own cars."""
from pathlib import Path
from contextlib import closing
import argparse,json,sqlite3,hashlib,shutil
from upgrade_adapter import adapt,audit

def build(source_db,test_root,updates,primary,output,overlay=None,thumbnail_cars=()):
 source_db,test_root,output=map(Path,(source_db,test_root,output));mount=test_root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount';live=mount/'mediapc/stripped/gamedbRC.slt'
 if output.exists():raise FileExistsError('Fresh output required')
 ids=[tid for sid,tid in updates]
 if len(set(ids))!=len(ids) or primary not in ids:raise ValueError('Duplicate target or undeclared primary identity')
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
 baseline=sha(live);output.mkdir(parents=True);files=output/'files';staged=files/'mediapc/stripped/gamedbRC.slt';staged.parent.mkdir(parents=True)
 with closing(sqlite3.connect(live.resolve().as_uri()+'?mode=ro',uri=True)) as b,closing(sqlite3.connect(staged)) as t,closing(sqlite3.connect(source_db.resolve().as_uri()+'?mode=ro',uri=True)) as s:
  media=b.execute('select MediaName from Data_Car where Id=?',(primary,)).fetchone()[0]
  for cid in ids:
   name=b.execute('select MediaName from Data_Car where Id=?',(cid,)).fetchone()
   if not name or not (mount/'mediapc/cars'/name[0].lower()).is_dir():raise ValueError('Installed own car missing')
  meta=dict(operation='update-calibration',version='0.9',newMedia=media,newCarId=primary,upgradeTargetCars=ids,upgradeBuildState='INCOMPLETE',baselineDatabaseSHA256=baseline,dependencyFiles=[],limitations=['Existing mechanical choices only; missing/ambiguous source tiers retain their native choice and are reported.','No new menus, body kits, source visual upgrades, generic drift runtime, rear steering or selectable spacers.','Native-only physics fields retained; exact source suspension/differential behavior is not claimed.'])
  (output/'package.json').write_text(json.dumps(meta,indent=2));b.backup(t)
  with t:
   reports=[adapt(s,t,sid,tid) for sid,tid in updates]
   if overlay:
    from install_package import allowed
    for asset in Path(overlay).rglob('*'):
     if asset.is_file():
      rel=asset.relative_to(overlay).as_posix();allowed(rel,media,primary)
      if rel.lower()=='mediapc/stripped/gamedbrc.slt':raise ValueError('Overlay cannot replace the generated database')
    shutil.copytree(overlay,files,dirs_exist_ok=True)
   for cid in thumbnail_cars:
    if cid!=primary:raise ValueError('Thumbnail update must belong to the primary package identity')
    for size in ['Big','Small']:
     if not (files/'mediapc/stripped/RC0'/f'Thumbnail_{cid}_{size}.swatchbin').is_file():raise ValueError('Thumbnail aliases missing')
    t.execute('update Data_Car set Thumbnail=? where Id=?',('game:\\Media\\Stripped\\RC0\\Thumbnail_'+str(cid)+'.png',cid))
   proof=audit(b,t,ids)
   if t.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Upgrade integrity failure')
  source_id=next(sid for sid,tid in updates if tid==primary);meta['sourceCar']=dict(mediaName=s.execute('select MediaName from Data_Car where Id=?',(source_id,)).fetchone()[0])
 if sha(live)!=baseline:raise ValueError('Live database changed during staging')
 from install_package import allowed
 rows=[];snap=[]
 for p in sorted(files.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(files).as_posix();allowed(rel,media,primary);rows.append(dict(path=rel,size=p.stat().st_size,sha256=sha(p)));snap.append(dict(path=rel,sha256=sha(mount/rel)))
 meta.update(upgradeBuildState='COMPLETE',upgradeReports=reports,upgradeAudit=proof,baselineTargets=snap)
 (output/'package.json').write_text(json.dumps(meta,indent=2));(output/'payload.json').write_text(json.dumps(rows,indent=2));return meta

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source-database','test-root','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--primary-car',required=True,type=int);p.add_argument('--update',action='append',required=True);p.add_argument('--overlay',type=Path);p.add_argument('--thumbnail-car',type=int,action='append',default=[]);a=p.parse_args()
 r=build(a.source_database,a.test_root,[tuple(map(int,v.split(':'))) for v in a.update],a.primary_car,a.output,a.overlay,a.thumbnail_car);print('SEALED_UPGRADE_CALIBRATION_RUNTIME_UNVERIFIED',r['upgradeTargetCars'])
