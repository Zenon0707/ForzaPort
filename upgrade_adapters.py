"""Reusable offline brake adapter. Input DBs are read-only; output is never installed."""
from pathlib import Path
import sqlite3,json,math
FIELDS=['FrontBrakeSize','FrontBrakeSizeMM','FrontBrakeTypeID','FrontCaliperPistons','RearBrakeSize','RearBrakeSizeMM','RearBrakeTypeID','RearCaliperPistons','GameFrictionScaleBraking','BrakeTorqueSlider','BrakeBiasSlider','BiasHandbrake','ReleasePointABS']
def stage_brakes(source_db,target_db,source_car,target_car,output):
 output=Path(output)
 if output.exists():raise FileExistsError(output)
 def ro(p):
  c=sqlite3.connect('file:'+Path(p).resolve().as_posix()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c
 s=ro(source_db);t=ro(target_db);source=[dict(r) for r in s.execute('select * from List_UpgradeBrakes where Ordinal=?',(source_car,))];target=[dict(r) for r in t.execute('select * from List_UpgradeBrakes where Ordinal=?',(target_car,))];ss=[r for r in source if r['IsStock']];ts=[r for r in target if r['IsStock']]
 if len(ss)!=1 or len(ts)!=1:raise ValueError('Ambiguous stock brake owner')
 upgrades=[r for r in source if not r['IsStock']]
 if not upgrades:raise NotImplementedError('No source upgrade endpoint; explicit absence policy required')
 stock=ss[0];race=max(upgrades,key=lambda r:r['Level']);tiers=sorted((r for r in target if not r['IsStock']),key=lambda r:r['Level'])
 if race['GameFrictionScaleBraking']<stock['GameFrictionScaleBraking']:raise ValueError('Source top tier decreases brake scalar; review manually')
 for r in [stock,race]:
  for f in ['FrontBrakeTypeID','RearBrakeTypeID']:
   a=s.execute('select BrakeType,PartName from List_BrakeType where BrakeTypeID=?',(r[f],)).fetchone();b=t.execute('select BrakeType,PartName from List_BrakeType where BrakeTypeID=?',(r[f],)).fetchone()
   if a is None or b is None or tuple(a)!=tuple(b):raise NotImplementedError('Brake type semantic mapping required: '+str(r[f]))
 output.mkdir(parents=True);d=sqlite3.connect(output/'gamedbRC.staged.slt');t.backup(d);rows=[]
 for row,i,total in [(ts[0],0,len(tiers))]+[(r,j+1,len(tiers)) for j,r in enumerate(tiers)]:
  fraction=i/total if total else 0;endpoint=race if fraction==1 else stock;values={f:endpoint[f] for f in FIELDS};values['GameFrictionScaleBraking']=stock['GameFrictionScaleBraking']+(race['GameFrictionScaleBraking']-stock['GameFrictionScaleBraking'])*fraction
  if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in values.values()):raise ValueError('Nonfinite brake value')
  d.execute('update List_UpgradeBrakes set '+','.join('"'+f+'"=?' for f in values)+' where Id=?',[*values.values(),row['Id']]);rows.append(dict(id=row['Id'],fraction=fraction,friction=values['GameFrictionScaleBraking']))
 d.commit();assert d.execute('pragma integrity_check').fetchone()[0]=='ok'
 for (table,) in t.execute("select name from sqlite_master where type='table'").fetchall():
  q='select * from "'+table+'"'+(' where Ordinal!='+str(int(target_car)) if table=='List_UpgradeBrakes' else '');assert [tuple(r) for r in t.execute(q)]==d.execute(q).fetchall(),table
 report=dict(status='OFFLINE_STAGED_RUNTIME_UNPROVEN',sourceCar=source_car,targetCar=target_car,rows=rows,policy='native existing intermediate tiers interpolate source stock/race friction endpoints; source stock hardware retained until race; target IDs/prices/ownership retained',unrepresentedSourceColumns=sorted(set(stock)-{x[1] for x in d.execute('pragma table_info(List_UpgradeBrakes)')}))
 (output/'brakes-report.json').write_text(json.dumps(report,indent=2));s.close();t.close();d.close();return report
