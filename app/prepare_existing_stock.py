"""Stage existing own-car stock updates alongside a fresh import, without installing."""
from pathlib import Path
from contextlib import closing
import argparse,sqlite3,json,shutil,hashlib
from stock_adapter import adapt
from stock_family import prepare
from stock_audio import adapt as audio
from package_validation import validate

def build(package,source_db,test_root,updates,output):
 package,source_db,test_root,output=map(Path,(package,source_db,test_root,output))
 if output.exists():raise FileExistsError('Fresh output required')
 validate(package);meta=json.loads((package/'package.json').read_text())
 mount=test_root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount';live=mount/'mediapc/stripped/gamedbRC.slt'
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 if sha(live)!=meta['baselineDatabaseSHA256']:raise ValueError('Live database changed; rebuild the fresh import')
 if len({tid for sid,tid in updates})!=len(updates) or any(tid==meta['newCarId'] for sid,tid in updates):raise ValueError('Duplicate update or fresh-import identity')
 shutil.copytree(package,output);meta['automaticBuildState']='INCOMPLETE';(output/'package.json').write_text(json.dumps(meta,indent=2))
 reports=[];db=output/'files/mediapc/stripped/gamedbRC.slt'
 with closing(sqlite3.connect(source_db.resolve().as_uri()+'?mode=ro',uri=True)) as s,closing(sqlite3.connect((mount/'media/stripped/gamedbRC.slt').resolve().as_uri()+'?mode=ro',uri=True)) as n,closing(sqlite3.connect(live.resolve().as_uri()+'?mode=ro',uri=True)) as baseline,closing(sqlite3.connect(db)) as t,t:
  for sid,tid in updates:
   own=baseline.execute('select MediaName from Data_Car where Id=?',(tid,)).fetchall()
   if len(own)!=1 or not (mount/'mediapc/cars'/own[0][0].lower()).is_dir():raise ValueError('Installed own-car asset folder/identity missing')
   if [tuple(r) for r in own]!=[tuple(r) for r in t.execute('select MediaName from Data_Car where Id=?',(tid,)).fetchall()]:raise ValueError('Update identity differs in staged database')
   source=s.execute('select MediaName from Data_Car where Id=?',(sid,)).fetchone()
   if source is None:raise ValueError('Missing source identity')
   row=dict(sourceCar=sid,targetCar=tid,targetMedia=own[0][0],sourceMedia=source[0])
   if s.execute('select count(*) from List_UpgradeMotor where Ordinal=? and IsStock=1',(sid,)).fetchone()[0]==0:row['family']=prepare(s,n,t,sid,tid)
   row['stock']=adapt(s,t,sid,tid);row['audio']=audio(s,n,t,sid,tid,mount);reports.append(row)
  if t.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity failure')
  from stock_delta import audit
  delta=audit(baseline,t,[tid for sid,tid in updates])
 for r in reports:
  meta['dependencyFiles'].append(dict(path=r['audio']['bank'],sha256=r['audio']['bankSHA256']))
 meta['stockUpdates']=reports;meta['stockDelta']=delta;meta['automaticBuildState']='COMPLETE'
 meta['limitations']+=['Includes explicitly declared existing-car stock calibration updates; no source spacer menu or rear steering emulation.','Stock mass/centre-of-mass endpoints copied; native upgraded weight/engine tiers remain approximate.']
 (output/'package.json').write_text(json.dumps(meta,indent=2));rows=[]
 for p in sorted((output/'files').rglob('*')):
  if p.is_file():rows.append(dict(path=p.relative_to(output/'files').as_posix(),size=p.stat().st_size,sha256=sha(p)))
 (output/'payload.json').write_text(json.dumps(rows,indent=2));validate(output)
 if sha(live)!=meta['baselineDatabaseSHA256']:raise ValueError('Live database changed during staging')
 return dict(status='STAGED_NOT_INSTALLED_RUNTIME_UNVERIFIED',package=str(output.resolve()),updates=reports)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['package','source-database','test-root','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--update',action='append',required=True,help='Explicit sourceCar:installedCar pair');a=p.parse_args()
 r=build(a.package,a.source_database,a.test_root,[tuple(map(int,v.split(':'))) for v in a.update],a.output);print(json.dumps(dict(status=r['status'],package=r['package']),indent=2))
