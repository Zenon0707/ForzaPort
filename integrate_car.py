"""Apply explicit source adapters to a fresh staged package; never installs or launches."""
from pathlib import Path
from contextlib import closing
from collections import Counter
import argparse,json,sqlite3,shutil,hashlib
from asset_package import finalize
from package_validation import validate

VERSION='0.9.0'
def apply(package,source_db,source_zip,config,output,tool,texture_runtime=None):
 package,source_db,source_zip,output,tool=map(Path,(package,source_db,source_zip,output,tool))
 if set(config)-{'schemaVersion','livery','palette','tyres','steering'} or config.get('schemaVersion')!=1:raise ValueError('Unknown adapter/schema; no unsupported feature silently applied')
 if output.exists():raise FileExistsError('Fresh adapter report directory required')
 meta=json.loads((package/'package.json').read_text())
 if meta.get('operation') not in (None,'new-import'):raise ValueError('Integration requires a complete new-import package')
 validate(package);output.mkdir(parents=True)
 meta['adapterBuildState']='INCOMPLETE';(package/'package.json').write_text(json.dumps(meta,indent=2))
 files=package/'files';own=files/'mediapc/cars'/meta['newMedia'].lower();db=files/'mediapc/stripped/gamedbRC.slt'
 snapshot=output/'database-before.slt';shutil.copy2(db,snapshot);features={}
 with closing(sqlite3.connect(source_db.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(db)) as target:
  source.row_factory=target.row_factory=sqlite3.Row
  matches=source.execute('select Id from Data_Car where lower(MediaName)=lower(?)',(source_zip.stem,)).fetchall()
  if len(matches)!=1:raise ValueError('Archive/source identity must resolve uniquely')
  source_car=matches[0][0];car_id=meta['newCarId']
  if meta.get('sourceCar',{}).get('mediaName',source_zip.stem).lower()!=source_zip.stem.lower():raise ValueError('Package/source car differs')
  donor=Path(config.get('livery',{}).get('nativeCar',meta.get('nativeCar','')))
  for setting in ('livery','palette'):
   if setting in config:
    native=Path(config[setting]['nativeCar'])
    if not native.is_file() or hashlib.sha256(native.read_bytes()).hexdigest()!=meta['nativeArchiveSHA256']:raise ValueError('Adapter native template differs from the registered donor')
  # Native archive must be explicitly supplied; never substitute a newer source donor.
  if 'livery' in config:
   if not texture_runtime or not donor.is_file():raise ValueError('Livery requires nativeCar and texture runtime')
   from livery_adapter import stage
   features['livery']=stage(source_zip,donor,own,output/'livery',tool,texture_runtime)
  if 'palette' in config:
   from palette_adapter import stage_palette
   p=config['palette']
   features['palette']=stage_palette(source_zip,p['nativeCar'],p['sourceMaterials'],p['nativeMaterials'],p['recipes'],own,output/'palette',tool,target,car_id,meta['newMedia'])
  if 'tyres' in config:
   from tyre_adapter import stage_tyres
   features['tyres']=stage_tyres(source,target,source_car,car_id,config['tyres']['selections'])
  if 'steering' in config:
   from steering_adapter import suspension_steering_plan
   levels=config['steering']['levels'];mapping={}
   for part,level in target.execute('select Id,Level from List_UpgradeSpringDamper where Ordinal=?',(car_id,)):
    if str(level) not in levels:raise ValueError('Explicit source policy required for every target suspension level')
    rows=source.execute('select Id from List_UpgradeSpringDamper where Ordinal=? and Level=?',(source_car,int(levels[str(level)]))).fetchall()
    if len(rows)!=1:raise ValueError('Source steering level missing/ambiguous')
    mapping[part]=rows[0][0]
   features['steering']=suspension_steering_plan(source,target,source_car,car_id,mapping)
  target.commit()
  # Prove isolation against the staged input, including all shared native rows.
  with closing(sqlite3.connect(snapshot)) as before:
   additive={'List_TireCompound','List_TireFrictionMultiCurve','List_TireFrictionCurve','List_TireAffectCurve'}
   for (table,) in before.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
    q='select * from "'+table+'"'
    if table in ('Combo_Colors','List_UpgradeTireCompound'):q+=' where Ordinal!='+str(int(car_id))
    a=Counter(tuple(r) for r in before.execute(q));b=Counter(tuple(r) for r in target.execute(q))
    if table in additive:
     if a-b:raise ValueError('Shared dependency row overwritten: '+table)
    elif a!=b:raise ValueError('Unrelated database rows changed: '+table)
 finalize(files,meta['newMedia'],meta['donorMedia'])
 meta.update(version=VERSION,adapterBuildState='COMPLETE',adapters=features)
 meta['limitations']+=['Adapters require runtime inspection on each new model','Steering mappings are plans only; generic runtime map reader not yet implemented','Anti-lag is an experimental Yaris runtime module and is not automatically installed']
 rows=[dict(path=p.relative_to(files).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size) for p in sorted(files.rglob('*')) if p.is_file()]
 (package/'package.json').write_text(json.dumps(meta,indent=2));(package/'payload.json').write_text(json.dumps(rows,indent=2))
 report=validate(package)|dict(version=VERSION,sourceCar=source_car,targetCar=car_id,features=features)
 data=json.dumps(report,indent=2).encode();(package/'adapter-validation.json').write_bytes(data);meta['adapterValidationSHA256']=hashlib.sha256(data).hexdigest();(package/'package.json').write_text(json.dumps(meta,indent=2))
 (output/'report.json').write_bytes(data);return report

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ('package','source-database','source-zip','plan','output','tool'):p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--texture-runtime',type=Path);a=p.parse_args()
 if a.output.exists() or a.output.resolve().is_relative_to(a.package.resolve()):raise ValueError('Fresh output outside input package required')
 shutil.copytree(a.package,a.output/'package')
 r=apply(a.output/'package',a.source_database,a.source_zip,json.loads(a.plan.read_text()),a.output/'adapters',a.tool,a.texture_runtime)
 print(json.dumps(dict(status=r['status'],package=str(a.output/'package'),features=list(r['features'])),indent=2))
if __name__=='__main__':main()
