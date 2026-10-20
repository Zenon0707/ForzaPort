"""Offline source-aware orchestration. Capability plans are mandatory; unsupported features stay explicit."""
from process_runner import run_process
import argparse,sqlite3,json,zipfile,subprocess,sys,hashlib
from pathlib import Path
VERSION='0.5.0'
def connect(p):
 c=sqlite3.connect('file:'+p.resolve().as_posix()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c
def owner_column(columns):
 return next((actual for wanted in ['Ordinal','CarBodyId','EngineID','DrivetrainID'] for actual in columns if actual.lower()==wanted.lower()),None)

def plan(source_db,target_db,archive):
 s=connect(source_db);t=connect(target_db);names={x[0] for x in t.execute("select name from sqlite_master where type='table'")};media=archive.stem
 cars=s.execute('select * from Data_Car where lower(MediaName)=lower(?)',(media,)).fetchall()
 if len(cars)!=1:raise ValueError('Source archive basename must uniquely identify Data_Car.MediaName: '+media)
 car=dict(cars[0]);ordinal=car['Id'];owners={};groups={};adapters={
 'geometry':{'status':'available_offline_rigid_parts','implementation':'ModelProbe --part-probe + --verify-part-geometry'},
 'materials':{'status':'approximation','reason':'Native recipes and texture conversion require source semantic roles; modern PBR parity unavailable'},
 'animations':{'status':'profile_measurement_required','reason':'Preserve native axes; derive pivots, plane normals, clearance and scale from source geometry'},
 'audio':{'status':'runtime_extension_required_for_exact_source','reason':'FH6 modular engine/intake/exhaust and upgrade variants are not equivalent to an FH2 bank name'},
 'track_spacing':{'status':'runtime_extension_required','reason':'Target has CarTrackOffsets but lacks independent source track-spacing upgrade tables and part enums'},
 'anti_lag':{'status':'runtime_extension_required','reason':'Turbo row alone does not implement off-throttle combustion/backfire behavior'},
 'steering_per_upgrade':{'status':'partial','reason':'Source suspension SteerMaxAngle/profile fields absent in target List_UpgradeSpringDamper'},
 'brakes':{'status':'available_offline_adapter','implementation':'upgrade_adapters.stage_brakes; explicit stock/race endpoint policy and enum guards'},
 'save_editing':{'status':'excluded','reason':'User-authorized test credit edit is separate from vehicle conversion'}}
 for group,key in [('CarBody','CarBodyID'),('Engine','EngineID'),('Drivetrain','DrivetrainID')]:
  rr=[dict(x) for x in s.execute('select * from List_Upgrade'+group+' where Ordinal=?',(ordinal,))];owners[group]=sorted({x[key] for x in rr});groups[group]=rr
 inventory=[]
 for (table,) in s.execute("select name from sqlite_master where type='table' and name like 'List_Upgrade%' order by name"):
  sc=[x[1] for x in s.execute('pragma table_info("'+table+'")')];owner=owner_column(sc)
  if not owner:continue
  ids={'ordinal':[ordinal],'carbodyid':owners['CarBody'],'engineid':owners['Engine'],'drivetrainid':owners['Drivetrain']}[owner.lower()];rows=[dict(x) for x in s.execute('select * from "'+table+'" where "'+owner+'" in('+','.join('?' for _ in ids)+')',ids)] if ids else []
  if not rows:continue
  tc=[x[1] for x in t.execute('pragma table_info("'+table+'")')] if table in names else []
  r=dict(table=table,ownerColumn=owner,sourceRows=len(rows),levels=sorted({r.get('Level',0) for r in rows}),status='schema_adapter_required' if tc else 'target_table_absent',commonColumns=sorted(set(sc)&set(tc)),unrepresentedColumns=sorted(set(sc)-set(tc)),nativeOnlyColumns=sorted(set(tc)-set(sc)))
  if table.endswith('Transmission'):r['unsupportedForwardGearCounts']=sorted({x['NumGears']-1 for x in rows if x.get('NumGears',0)>9});r['guards']=['reverse plus at most8forward ratios','non-stock manufacturer must resolve','every level needs a native menu descriptor']
  if table=='List_UpgradeBrakes':r['guards']=['stock-relative progression must not be silently replaced by weaker donor brakes','brake enum meanings must match']
  if 'TrackSpacing' in table:r['status']='runtime_extension_required'
  inventory.append(r)
 with zipfile.ZipFile(archive) as z:
  entries=z.namelist();parts=[n for n in entries if n.lower().endswith('.modelbin')];mojo=next((n for n in entries if n.lower().endswith('mojoconfig.xml')),None);norm=z.read(mojo).decode('utf-8-sig') if mojo else None
 result=dict(version=VERSION,status='OFFLINE_PLAN_NOT_INSTALLABLE',source=dict(carId=ordinal,mediaName=media,archive=str(archive.resolve()),sourceDatabase=str(source_db.resolve())),targetDatabase=str(target_db.resolve()),owners=owners,conversions=groups,parts=dict(count=len(parts),recommendedFirstPiece=next((p for p in parts if p.lower().endswith('/hood_a.modelbin')),None)),gaugeNormalisersXML=norm,features=adapters,upgrades=inventory,validationRules=['isolate all source owners/dependencies','preserve IDs for existing installed selections','validate menu joins/manufacturers/labels','preserve proven common assets across body kits','geometry equivalence and material counts before staging','runtime verification is separate; no automatic install or launch'])
 s.close();t.close();return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['plan','part']);p.add_argument('--source-database',type=Path,required=True);p.add_argument('--database',type=Path,required=True);p.add_argument('--source-zip',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--donor-zip',type=Path);p.add_argument('--donor-id',type=int);p.add_argument('--media-name');p.add_argument('--part');p.add_argument('--stage-brakes',action='store_true');a=p.parse_args();out=a.output.resolve()
 if out.exists():raise FileExistsError('Output exists; use a fresh staging directory')
 profile=plan(a.source_database,a.database,a.source_zip)
 if a.mode=='plan':out.mkdir(parents=True)
 else:
  if not all([a.donor_zip,a.donor_id,a.media_name]):p.error('part mode requires donor-zip, donor-id and a unique media-name')
  part=a.part or profile['parts']['recommendedFirstPiece']
  if not part:raise ValueError('No unambiguous first rigid part; choose --part')
  run_process([sys.executable,str(Path(__file__).with_name('forza_port.py')),'--database',str(a.database),'--donor-id',str(a.donor_id),'--media-name',a.media_name,'--source-zip',str(a.source_zip),'--donor-zip',str(a.donor_zip),'--output',str(out),'--part',part,'--no-output-zip'],check=True)

  if a.stage_brakes:
   from upgrade_adapters import stage_brakes
   manifest=json.loads((out/'manifest.json').read_text())
   try:profile['brakeStage']=stage_brakes(a.source_database,out/'registration/gamedbRC.staged.slt',profile['source']['carId'],manifest['identity']['new_id'],out/'brakes')
   except NotImplementedError as e:profile['brakeStage']={'status':'EXPLICITLY_WITHHELD','reason':str(e)}
  manifest=json.loads((out/'manifest.json').read_text());manifest['version']=VERSION;manifest['source_plan']='port-plan.json';(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
 (out/'port-plan.json').write_text(json.dumps(profile,indent=2),encoding='utf-8');print(json.dumps({'status':profile['status'],'source':profile['source']['mediaName'],'parts':profile['parts']['count'],'upgradeTables':len(profile['upgrades']),'output':str(out)},indent=2))
if __name__=='__main__':main()
