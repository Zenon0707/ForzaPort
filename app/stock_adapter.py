"""Stage automatic source stock geometry/powertrain values on isolated native owners."""
from pathlib import Path
from contextlib import closing
import sqlite3,json,math,argparse
from electric_adapter import adapt as electric

def one(c,q,args):
 r=c.execute(q,args).fetchall()
 if len(r)!=1:raise ValueError('Ambiguous/missing stock identity: '+q)
 return dict(r[0])
def columns(c,t):return [r[1] for r in c.execute('pragma table_info("'+t+'")')]
def neutral_component(row):
 # Only an explicitly neutral stock placeholder may lack a native counterpart.
 ignored={'Id','EngineID','Ordinal','Level','IsStock'}
 neutral={'ManufacturerID':0,'PartsStringID':0,'Price':0,'MassDiff':0,'WeightDistDiff':0,'releaseOrder':0,'DragScale':1,'WindInstabilityScale':1,'MaxScaleScale':1}
 return row.get('IsStock')==1 and all(k in ignored or (k in neutral and v==neutral[k]) for k,v in row.items())

def adapt(s,t,sid,tid):
 s.row_factory=t.row_factory=sqlite3.Row;sc=one(s,'select * from Data_Car where Id=?',(sid,));tc=one(t,'select * from Data_Car where Id=?',(tid,));changes=[];unsupported=[]
 def update(table,key,ident,values):
  if any(isinstance(v,float) and not math.isfinite(v) for v in values.values()):raise ValueError('Nonfinite source value')
  if values:t.execute('update "'+table+'" set '+','.join('"'+k+'"=?' for k in values)+' where "'+key+'"=?',list(values.values())+[ident]);changes.append(dict(table=table,id=ident,fields=list(values)))
 def owner(group,key):
  sr=one(s,'select * from List_Upgrade'+group+' where Ordinal=? and IsStock=1',(sid,));tr=one(t,'select * from List_Upgrade'+group+' where Ordinal=? and IsStock=1',(tid,))
  if t.execute('select count(distinct Ordinal) from List_Upgrade'+group+' where '+key+'=?',(tr[key],)).fetchone()[0]!=1:raise ValueError('Shared target '+group+' owner; isolate first')
  return sr,tr
 sb,tb=owner('CarBody','CarBodyID');body=one(s,'select * from Data_CarBody where Id=?',(sb['CarBodyID'],))
 if not (0.5<body['Wheelbase']<12 and 0.5<body['ModelFrontTrackOuter']<5 and 0.5<body['ModelRearTrackOuter']<5):raise ValueError('Unproven geometry units/range')
 update('Data_CarBody','Id',tb['CarBodyID'],{k:v for k,v in body.items() if k in columns(t,'Data_CarBody') and k!='Id'})
 from geometry_adapter import adapt as geometry
 geometry_report=geometry(s,t,sid,tid,sb['CarBodyID'],tb['CarBodyID'])
 vehicle=['GameTorqueScale','CurbWeight','WeightDistribution','NumGears','FrontTireWidthMM','FrontTireAspect','FrontWheelDiameterIN','RearTireWidthMM','RearTireAspect','RearWheelDiameterIN','FrontStockRideHeight','RearStockRideHeight']
 update('Data_Car','Id',tid,{k:sc[k] for k in vehicle if k in columns(t,'Data_Car')})
 sm=s.execute('select count(*) from List_UpgradeMotor where Ordinal=? and IsStock=1',(sid,)).fetchone()[0];se=s.execute('select count(*) from List_UpgradeEngine where Ordinal=? and IsStock=1',(sid,)).fetchone()[0]
 if sm and se:raise NotImplementedError('Hybrid engine/motor topology requires an explicit adapter')
 if sm:
  er=electric(s,t,sid,tid);changes.append(dict(electric=er))
 else:
  source,target=owner('Engine','EngineID');eid=source['EngineID'];teid=target['EngineID'];engine=one(s,'select * from Data_Engine where EngineID=?',(eid,));native=one(t,'select * from Data_Engine where EngineID=?',(teid,))
  # Layout changes require the complete compatible native engine family; no guessing.
  if engine['ConfigID']!=native['ConfigID']:raise NotImplementedError('Combustion layout/cylinder change requires a compatible donor engine')
  if engine['CylinderID']!=native['CylinderID']:
   from engine_compatibility import cylinder_approximation
   changes.append(dict(engineApproximation=cylinder_approximation(s,t,engine,native)))
  rootfields={k:v for k,v in engine.items() if k in columns(t,'Data_Engine') and k not in ['EngineID','MediaName','EngineName','ConfigID','CylinderID','AspirationID_Stock','VariableTimingID']}
  if engine['VariableTimingID']!=native['VariableTimingID']:raise NotImplementedError('Variable timing topology mismatch')
  if engine['AspirationID_Stock']!=native['AspirationID_Stock']:raise NotImplementedError('Aspiration topology mismatch')
  update('Data_Engine','EngineID',teid,rootfields)
  for (table,) in s.execute("select name from sqlite_master where type='table' and name like 'List_UpgradeEngine%'").fetchall():
   cc=columns(s,table);nc=columns(t,table)
   if 'EngineID' not in cc or 'IsStock' not in cc or not nc:continue
   sr=s.execute('select * from "'+table+'" where EngineID=? and IsStock=1',(eid,)).fetchall();tr=t.execute('select * from "'+table+'" where EngineID=? and IsStock=1',(teid,)).fetchall()
   if not sr:continue
   if len(sr)==1 and not tr and neutral_component(dict(sr[0])):
    unsupported.append(table+': neutral source stock placeholder has no native component; no target row added');continue
   if len(sr)!=1 or len(tr)!=1:raise NotImplementedError('Stock component topology mismatch: '+table)
   sr=dict(sr[0]);tr=dict(tr[0]);vals={}
   for k,v in sr.items():
    if k not in nc:unsupported.append(table+'.'+k);continue
    if k in ['Id','Ordinal','EngineID','Level','IsStock','ManufacturerID','Price','MassDiff','WeightDistDiff']:continue
    if k=='TorqueCurveFullThrottleID':
     curve=one(s,'select * from List_TorqueCurve where TorqueCurveID=?',(v,));new=t.execute('select coalesce(max(TorqueCurveID),0)+1 from List_TorqueCurve').fetchone()[0];curve['TorqueCurveID']=new;ks=columns(t,'List_TorqueCurve')
     if set(ks)-set(curve):raise ValueError('Torque schema mismatch')
     if any(isinstance(x,float) and not math.isfinite(x) for x in curve.values()):raise ValueError('Nonfinite torque curve')
     t.execute('insert into List_TorqueCurve('+','.join('"'+k+'"' for k in ks)+') values('+','.join('?' for _ in ks)+')',[curve[k] for k in ks]);vals[k]=new
    elif k.lower().endswith('id'):unsupported.append(table+'.'+k)
    else:vals[k]=v
   update(table,'Id',tr['Id'],vals)
  sd,td=owner('Drivetrain','DrivetrainID');st=one(s,'select * from List_UpgradeDrivetrainTransmission where DrivetrainID=? and IsStock=1',(sd['DrivetrainID'],));tt=one(t,'select * from List_UpgradeDrivetrainTransmission where DrivetrainID=? and IsStock=1',(td['DrivetrainID'],))
  if not 1<=sc['NumGears']<=8 or st['NumGears']!=sc['NumGears']+1 or st['GearRatio0']>=0 or any(st['GearRatio'+str(i)]<=0 for i in range(1,sc['NumGears']+1)):raise NotImplementedError('Gear-count/range convention unsupported')
  update('List_UpgradeDrivetrainTransmission','Id',tt['Id'],{k:v for k,v in st.items() if k in columns(t,'List_UpgradeDrivetrainTransmission') and k not in ['Id','DrivetrainID','Level','IsStock','ManufacturerID','MassDiff','Price']})
  from clutch_adapter import adapt as clutch
  changes.append(dict(clutch=clutch(s,t,sd['DrivetrainID'],td['DrivetrainID'])))
  drive=one(s,'select * from Data_Drivetrain where DrivetrainID=?',(sd['DrivetrainID'],))
  sp=one(s,'select * from Powertrains where Id=?',(sd['PowertrainId'],))
  np=one(t,'select * from Powertrains where DrivetrainId=? and EnginePlacementId=?',(sp['DrivetrainId'],sp['EnginePlacementId']))
  if one(s,'select * from List_DriveType where ID=?',(drive['DrivetypeID'],))['DriveType']!=one(t,'select * from List_DriveType where ID=?',(drive['DrivetypeID'],))['DriveType']:raise ValueError('Drive type semantic mismatch')
  update('Data_Drivetrain','DrivetrainID',td['DrivetrainID'],{k:drive[k] for k in ['DrivetypeID','EngineMountingDirection','ShiftSystemID']})
  update('List_UpgradeDrivetrain','Id',td['Id'],dict(PowertrainId=np['Id']))
  update('Data_Car','Id',tid,dict(DriveTypeID=drive['DrivetypeID'],PowertrainID=np['Id']))
 from vehicle_stats import adapt as stats
 changes.append(dict(showroom=stats(s,t,sid,tid)))
 # Source ownership must never overwrite the new native car identity.
 if not sm:one(t,'select * from List_UpgradeEngine where Ordinal=? and IsStock=1',(tid,))
 return dict(status='STAGED_SOURCE_STOCK_RUNTIME_UNVERIFIED',sourceCar=sid,targetCar=tid,changes=changes,geometry=geometry_report,unsupportedFields=unsupported,limits=['Stock endpoints only; native upgrade tiers are not recalibrated.','Body dimensions and tracks imported; source animation/suspension rig and contact behavior are not proven.','No source aero, assist or complete tire physics fidelity claim.','Compatible combustion family required; EVs use isolated motor adapter; hybrids blocked.'])

def choose_compatible_donor(source,native,source_car):
 source.row_factory=native.row_factory=sqlite3.Row
 source_engine=one(source,'select e.* from Data_Engine e join List_UpgradeEngine u on u.EngineID=e.EngineID where u.Ordinal=? and u.IsStock=1',(source_car['Id'],))
 rows=native.execute('select c.Id,c.MediaName,c.CurbWeight,c.DriveTypeID from Data_Car c join List_UpgradeEngine u on u.Ordinal=c.Id join Data_Engine e on e.EngineID=u.EngineID where u.IsStock=1 and e.ConfigID=? and e.CylinderID=? and e.AspirationID_Stock=? and e.VariableTimingID=?',(source_engine['ConfigID'],source_engine['CylinderID'],source_engine['AspirationID_Stock'],source_engine['VariableTimingID'])).fetchall()
 if not rows:raise NotImplementedError('No native combustion donor with matching layout/cylinders/aspiration')
 return min(rows,key=lambda r:(r['DriveTypeID']!=source_car['DriveTypeID'],abs(r['CurbWeight']-source_car['CurbWeight']),r['Id']))['Id']

def stage(source,target,sid,tid,output):
 out=Path(output)
 if out.exists():raise FileExistsError(out)
 out.parent.mkdir(parents=True,exist_ok=True)
 try:
  with closing(sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)) as s,closing(sqlite3.connect(Path(target).resolve().as_uri()+'?mode=ro',uri=True)) as base,closing(sqlite3.connect(out)) as t:
   base.backup(t)
   with t:report=adapt(s,t,sid,tid)
   if t.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Integrity failure')
 except Exception:out.unlink(missing_ok=True);raise
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','target','output']:p.add_argument('--'+key,required=True)
 p.add_argument('--source-car',required=True,type=int);p.add_argument('--target-car',required=True,type=int);a=p.parse_args();report=stage(a.source,a.target,a.source_car,a.target_car,a.output);Path(a.output+'.report.json').write_text(json.dumps(report,indent=2));print(report['status'])
