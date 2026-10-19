"""Stage isolated stock EV motor, torque curve and transmission values. No installation."""
from pathlib import Path
from contextlib import closing
import sqlite3,json,math,argparse

def adapt(s,t,source_car,target_car):
 s.row_factory=t.row_factory=sqlite3.Row
 def one(c,q,args):
  r=c.execute(q,args).fetchall()
  if len(r)!=1:raise ValueError('Expected one stock owner: '+q)
  return dict(r[0])
 def insert(table,row):
  cols=[r[1] for r in t.execute('pragma table_info("'+table+'")')];row={k:v for k,v in row.items() if k in cols};ks=list(row)
  t.execute('insert into "'+table+'"('+','.join('"'+k+'"' for k in ks)+') values('+','.join('?' for _ in ks)+')',list(row.values()))
 def fresh(table,key):return t.execute('select coalesce(max("'+key+'"),0)+1 from "'+table+'"').fetchone()[0]
 sc=one(s,'select * from Data_Car where Id=?',(source_car,));tc=one(t,'select * from Data_Car where Id=?',(target_car,))
 for c,car in [(s,sc),(t,tc)]:
  if one(c,'select * from List_EngineConfig where ConfigID=?',(car['EngineConfigID'],))['EngineConfig']!='E':raise ValueError('Both cars must be electric')
 sm=one(s,'select * from List_UpgradeMotor where Ordinal=? and IsStock=1',(source_car,));tm=one(t,'select * from List_UpgradeMotor where Ordinal=? and IsStock=1',(target_car,))
 motor=one(s,'select * from Data_Motor where MotorID=?',(sm['MotorID'],));curve=one(s,'select * from List_TorqueCurve where TorqueCurveID=?',(motor['TorqueCurveFullThrottleID'],))
 sd=one(s,'select * from List_UpgradeDrivetrain where Ordinal=? and IsStock=1',(source_car,));td=one(t,'select * from List_UpgradeDrivetrain where Ordinal=? and IsStock=1',(target_car,))
 if t.execute('select count(*) from List_UpgradeDrivetrain where DrivetrainID=?',(td['DrivetrainID'],)).fetchone()[0]!=1:raise ValueError('Shared target drivetrain; clone first')
 st=one(s,'select * from List_UpgradeDrivetrainTransmission where DrivetrainID=? and IsStock=1',(sd['DrivetrainID'],));tt=one(t,'select * from List_UpgradeDrivetrainTransmission where DrivetrainID=? and IsStock=1',(td['DrivetrainID'],))
 gears=int(sc['NumGears'])
 if st['NumGears']!=gears+1 or not 1<=gears<=8 or st['GearRatio0']>=0 or any(st['GearRatio'+str(i)]<=0 for i in range(1,gears+1)):raise ValueError('Unproven gear-count convention')
 for row in [motor,curve,st]:
  if any(isinstance(v,float) and not math.isfinite(v) for v in row.values()):raise ValueError('Nonfinite source value')
 if not 1<=curve['NumTorqueValues']<=246 or not 1<=motor['NumRPMEntriesArray']<=246 or motor['RedlineRPM']<=0:raise ValueError('Invalid motor curve bounds')
 # Resolve powertrain and drive type by semantic fields rather than blindly copying IDs.
 sp=one(s,'select * from Powertrains where Id=?',(sd['PowertrainId'],));np=one(t,'select * from Powertrains where DrivetrainId=? and EnginePlacementId=?',(sp['DrivetrainId'],sp['EnginePlacementId']))
 drive=one(s,'select * from Data_Drivetrain where DrivetrainID=?',(sd['DrivetrainID'],))
 if one(s,'select * from List_DriveType where ID=?',(drive['DrivetypeID'],))['DriveType']!=one(t,'select * from List_DriveType where ID=?',(drive['DrivetypeID'],))['DriveType']:raise ValueError('Drive type semantic mismatch')
 oldmotor=tm['MotorID']
 if t.execute('select count(distinct Ordinal) from List_UpgradeMotor where MotorID=?',(oldmotor,)).fetchone()[0]!=1:raise ValueError('Shared target motor; clone before adaptation')
 # An installed garage stores motor-part IDs. Recalibrate the isolated owner in place.
 curve['TorqueCurveID']=fresh('List_TorqueCurve','TorqueCurveID');motor['MotorID']=oldmotor;motor['TorqueCurveFullThrottleID']=curve['TorqueCurveID'];motor['MediaName']=one(t,'select * from Data_Motor where MotorID=?',(oldmotor,))['MediaName']
 insert('List_TorqueCurve',curve)
 fields=[r[1] for r in t.execute('pragma table_info(Data_Motor)') if r[1] in motor and r[1]!='MotorID']
 t.execute('update Data_Motor set '+','.join('"'+f+'"=?' for f in fields)+' where MotorID=?',[*[motor[f] for f in fields],oldmotor])
 fields=[r[1] for r in t.execute('pragma table_info(List_UpgradeDrivetrainTransmission)') if r[1] in st and r[1] not in ['Id','DrivetrainID','Level','IsStock','ManufacturerID','MassDiff','Price']]
 t.execute('update List_UpgradeDrivetrainTransmission set '+','.join('"'+f+'"=?' for f in fields)+' where Id=?',[*[st[f] for f in fields],tt['Id']])
 t.execute('update Data_Drivetrain set DrivetypeID=?,EngineMountingDirection=?,ShiftSystemID=? where DrivetrainID=?',(drive['DrivetypeID'],drive['EngineMountingDirection'],drive['ShiftSystemID'],td['DrivetrainID']))
 t.execute('update List_UpgradeDrivetrain set PowertrainId=? where Id=?',(np['Id'],td['Id']))
 t.execute('update Data_Car set NumGears=?,DriveTypeID=?,PowertrainID=?,CurbWeight=?,WeightDistribution=? where Id=?',(gears,drive['DrivetypeID'],np['Id'],sc['CurbWeight'],sc['WeightDistribution'],target_car))
 from clutch_adapter import adapt as clutch
 clutch_report=clutch(s,t,sd['DrivetrainID'],td['DrivetrainID'])
 return dict(status='STAGED_STOCK_EV_RUNTIME_UNVERIFIED',sourceCar=source_car,targetCar=target_car,motorId=motor['MotorID'],curveId=curve['TorqueCurveID'],forwardGears=gears,ratios=[st['GearRatio'+str(i)] for i in range(1,gears+1)],finalDrive=st['FinalDriveRatio'],clutch=clutch_report,unrepresentedTransmissionFields=sorted(set(st)-{r[1] for r in t.execute('pragma table_info(List_UpgradeDrivetrainTransmission)')}),limitations=['Stock transmission only; upgraded gearboxes retain native values.','Native motor audio/media retained.','Differential, AWD torque split, aero and control behavior still need dedicated adaptation.','Visual conversion is separate. No live files changed.'])

def stage(source,target,source_car,target_car,output):
 output=Path(output)
 if output.exists():raise FileExistsError(output)
 if output.resolve() in [Path(source).resolve(),Path(target).resolve()]:raise ValueError('Output must be new')
 output.parent.mkdir(parents=True,exist_ok=True)
 try:
  with closing(sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)) as s,closing(sqlite3.connect(Path(target).resolve().as_uri()+'?mode=ro',uri=True)) as original,closing(sqlite3.connect(output)) as t:
   original.backup(t)
   with t:r=adapt(s,t,source_car,target_car)
   if t.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity failed')
 except Exception:
  output.unlink(missing_ok=True);raise
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ['source','target','output']:p.add_argument('--'+k,required=True)
 p.add_argument('--source-car',type=int,required=True);p.add_argument('--target-car',type=int,required=True);a=p.parse_args();r=stage(a.source,a.target,a.source_car,a.target_car,a.output);Path(a.output+'.report.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
