"""Adapt representable mechanical choices while preserving installed part IDs and visual graphs."""
from collections import Counter
import math,sqlite3
from stock_adapter import one,columns
from tyre_adapter import stage_tyres

CAR_TABLES=['List_UpgradeBrakes','List_UpgradeSpringDamper','List_UpgradeAntiSwayFront','List_UpgradeAntiSwayRear']
BODY_TABLES=['List_UpgradeCarBodyWeight','List_UpgradeCarBodyTireWidthFront','List_UpgradeCarBodyTireWidthRear']
DRIVE_TABLES=['List_UpgradeDrivetrainClutch','List_UpgradeDrivetrainDifferential','List_UpgradeDrivetrainDriveline','List_UpgradeDrivetrainTransmission']
DEPENDENCIES={'FrontSpringDamperPhysicsID':('List_SpringDamperPhysics','SpringDamperPhysicsID'),'RearSpringDamperPhysicsID':('List_SpringDamperPhysics','SpringDamperPhysicsID'),'AntiSwayPhysicsID':('List_AntiSwayPhysics','AntiSwayPhysicsID'),'TorqueCurveFullThrottleID':('List_TorqueCurve','TorqueCurveID')}
ADDITIVE={'List_SpringDamperPhysics','List_AntiSwayPhysics','List_TorqueCurve','List_TireCompound','List_TireFrictionMultiCurve','List_TireFrictionCurve','List_TireAffectCurve'}

def owners(c,cid):
 return {group:one(c,'select * from List_Upgrade'+group+' where Ordinal=? and IsStock=1',(cid,))[key] for group,key in [('CarBody','CarBodyID'),('Drivetrain','DrivetrainID')]}|{group:(lambda rows:rows[0][0] if len(rows)==1 else None)(c.execute('select '+key+' from List_Upgrade'+group+' where Ordinal=? and IsStock=1',(cid,)).fetchall()) for group,key in [('Engine','EngineID'),('Motor','MotorID')]}

def adapt(s,t,sid,tid,suspension_parts=None):
 s.row_factory=t.row_factory=sqlite3.Row;so,to=owners(s,sid),owners(t,tid);parts=[];skipped=[];copies=[];cache={}
 if suspension_parts and not set(suspension_parts)<={r[0] for r in t.execute('select Id from List_UpgradeSpringDamper where Ordinal=?',(tid,))}:raise ValueError('Experimental suspension owner mismatch')
 for group,key in [('CarBody','CarBodyID'),('Drivetrain','DrivetrainID'),('Engine','EngineID'),('Motor','MotorID')]:
  if to[group] is not None and t.execute('select count(distinct Ordinal) from List_Upgrade'+group+' where '+key+'=?',(to[group],)).fetchone()[0]!=1:raise ValueError('Shared target upgrade owner: '+group)
 engine_compatible=True
 if so['Engine'] is not None and to['Engine'] is not None:
  se=one(s,'select * from Data_Engine where EngineID=?',(so['Engine'],));te=one(t,'select * from Data_Engine where EngineID=?',(to['Engine'],))
  if any(se[k]!=te[k] for k in ['ConfigID','AspirationID_Stock','VariableTimingID']):raise ValueError('Incompatible engine family for upgrade calibration')
  if se['CylinderID']!=te['CylinderID']:
   from engine_compatibility import cylinder_approximation
   approximation=cylinder_approximation(s,t,se,te);engine_compatible=False
   skipped.append(dict(table='List_UpgradeEngine*',reason='Native engine upgrade tiers retained for cylinder approximation',approximation=approximation))
 tables={r[0] for r in t.execute("select name from sqlite_master where type='table'")}
 engine_tables=[name for name in tables if name.startswith('List_UpgradeEngine') and name!='List_UpgradeEngine' and 'EngineID' in columns(t,name)]
 specs=[(name,'Ordinal',sid,tid) for name in CAR_TABLES]+[(name,'CarBodyId',so['CarBody'],to['CarBody']) for name in BODY_TABLES]+[(name,'DrivetrainID',so['Drivetrain'],to['Drivetrain']) for name in DRIVE_TABLES]
 if engine_compatible and so['Engine'] is not None and to['Engine'] is not None:specs += [(name,'EngineID',so['Engine'],to['Engine']) for name in sorted(engine_tables)]
 if so['Motor'] is not None and to['Motor'] is not None:specs += [('List_UpgradeMotorParts','MotorID',so['Motor'],to['Motor'])]
 def fresh(table,key):return t.execute('select coalesce(max("'+key+'"),0)+1 from "'+table+'"').fetchone()[0]
 def clone(table,key,source_id,template_id):
  token=(table,source_id,template_id)
  if token in cache:return cache[token]
  src=one(s,'select * from "'+table+'" where "'+key+'"=?',(source_id,));row=one(t,'select * from "'+table+'" where "'+key+'"=?',(template_id,));new=fresh(table,key)
  for field in row:
   if field in src and field!=key and not field.lower().endswith('id'):row[field]=src[field]
  if 'Ordinal' in row:row['Ordinal']=tid
  row[key]=new
  if any(isinstance(v,float) and not math.isfinite(v) for v in row.values()):raise ValueError('Nonfinite upgrade dependency')
  keys=list(row);t.execute('insert into "'+table+'"('+','.join('"'+k+'"' for k in keys)+') values('+','.join('?' for k in keys)+')',list(row.values()));cache[token]=new;copies.append(dict(table=table,source=source_id,target=new));return new
 for table,key,source_owner,target_owner in specs:
  if not columns(s,table) or table not in tables:continue
  sources=[dict(r) for r in s.execute('select * from "'+table+'" where "'+key+'"=?',(source_owner,))]
  for row in t.execute('select * from "'+table+'" where "'+key+'"=?',(target_owner,)).fetchall():
   row=dict(row);level=row['Level'];source_level=level-100 if level>=100 else level
   candidates=[r for r in sources if bool(r['IsStock'])==bool(row['IsStock']) and (row['IsStock'] or r['Level']==source_level)]
   if table=='List_UpgradeSpringDamper' and suspension_parts and row['Id'] in suspension_parts:
    candidates=[r for r in sources if r['Id']==suspension_parts[row['Id']] and bool(r['IsStock'])==bool(row['IsStock'])]
    if len(candidates)!=1:raise ValueError('Experimental suspension source mismatch')
   if len(candidates)!=1:skipped.append(dict(table=table,targetPart=row['Id'],level=level,reason='Missing/ambiguous equivalent source choice; native choice retained'));continue
   src=candidates[0]
   if table=='List_UpgradeDrivetrainTransmission' and not 2<=src['NumGears']<=9:skipped.append(dict(table=table,targetPart=row['Id'],reason='Gear count exceeds native convention'));continue
   vals={};unrepresented=[]
   for field,value in src.items():
    low=field.lower()
    if field not in row:unrepresented.append(field);continue
    if low in ['id',key.lower(),'ordinal','level','isstock','manufacturerid','price','partsstringid','requiresgraphics','medianame','displayname']:continue
    if field in DEPENDENCIES:
     dep,pk=DEPENDENCIES[field];vals[field]=clone(dep,pk,value,row[field])
    elif low.endswith('id'):unrepresented.append(field)
    elif isinstance(value,(int,float)):
     if isinstance(value,float) and not math.isfinite(value):raise ValueError('Nonfinite upgrade scalar')
     vals[field]=value
   if vals:t.execute('update "'+table+'" set '+','.join('"'+k+'"=?' for k in vals)+' where Id=?',list(vals.values())+[row['Id']])
   parts.append(dict(table=table,targetPart=row['Id'],sourcePart=src['Id'],fields=list(vals),unrepresented=unrepresented))
 selections=[]
 for r in t.execute('select Level,IsStock from List_UpgradeTireCompound where Ordinal=?',(tid,)):
  level,stock=r;sl=level-100 if level>=100 else level
  rows=s.execute('select Id,Level from List_UpgradeTireCompound where Ordinal=? and '+('IsStock=1' if stock else 'IsStock=0 AND Level=?'),(sid,) if stock else (sid,sl)).fetchall()
  if len(rows)==1:selections.append(dict(targetLevel=level,sourceLevel=rows[0][1],sourcePartID=rows[0][0]))
  else:skipped.append(dict(table='List_UpgradeTireCompound',level=level,reason='Missing/ambiguous source tyre; native choice retained'))
 tyres=stage_tyres(s,t,sid,tid,selections)
 return dict(sourceCar=sid,targetCar=tid,parts=parts,dependencies=copies,tyres=tyres,skipped=skipped,limits=['Existing mechanical choices only; no new menus, body kits, engine swaps or source upgrade geometry.','Source-only steering/rear-steering, damage, advanced damping and differential profiles are reported, not emulated.','Installed part IDs preserved, including tested Yaris drift/tyre selections.'])

def audit(before,after,car_ids):
 before.row_factory=after.row_factory=sqlite3.Row;domains={cid:owners(before,cid) for cid in car_ids};changed={}
 def allowed(table,row):
  for cid,o in domains.items():
   if table=='Data_Car' and row['Id']==cid:return True
   if table in CAR_TABLES+['List_UpgradeTireCompound'] and row['Ordinal']==cid:return True
   if table in BODY_TABLES and row['CarBodyId']==o['CarBody']:return True
   if table in DRIVE_TABLES and row['DrivetrainID']==o['Drivetrain']:return True
   if table.startswith('List_UpgradeEngine') and table!='List_UpgradeEngine' and 'EngineID' in row.keys() and row['EngineID']==o['Engine']:return True
   if table=='List_UpgradeMotorParts' and row['MotorID']==o['Motor']:return True
  return False
 for (table,) in before.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
  rows=before.execute('select * from "'+table+'"').fetchall();remaining=Counter(tuple(r) for r in after.execute('select * from "'+table+'"'))
  for row in rows:
   value=tuple(row)
   if remaining[value]:remaining[value]-=1;continue
   if table in ADDITIVE or not allowed(table,row):raise ValueError('Unrelated/shared original upgrade row changed: '+table)
   if 'Id' in row.keys():
    replacements=after.execute('select * from "'+table+'" where Id=?',(row['Id'],)).fetchall()
    if len(replacements)!=1:raise ValueError('Installed upgrade identity removed/replaced')
    replacement=dict(replacements[0])
    guards=['Ordinal','CarBodyId','EngineID','MotorID','DrivetrainID','Level','IsStock'] if table!='Data_Car' else [k for k in row.keys() if k!='Thumbnail']
    if any(k in row.keys() and row[k]!=replacement[k] for k in guards):raise ValueError('Installed upgrade owner/selection changed')
   changed[table]=changed.get(table,0)+1
  if table not in ADDITIVE and sum(remaining.values())!=changed.get(table,0):raise ValueError('Unexpected added/deleted upgrade rows: '+table)
 for cid in car_ids:
  if owners(after,cid)!=domains[cid]:raise ValueError('Upgrade owner identity changed')
 return dict(status='UPGRADE_ISOLATION_PASSED',cars=sorted(car_ids),changedRows=changed)
