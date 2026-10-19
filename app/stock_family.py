"""Isolate a compatible native stock engine family before source calibration. No asset writes."""
import sqlite3
from stock_adapter import one, columns, choose_compatible_donor

def prepare(source,native,target,source_car,target_car):
 source.row_factory=native.row_factory=target.row_factory=sqlite3.Row
 sc=one(source,'select * from Data_Car where Id=?',(source_car,))
 if source.execute('select count(*) from List_UpgradeMotor where Ordinal=? and IsStock=1',(source_car,)).fetchone()[0]:
  raise NotImplementedError('Engine family replacement is combustion only')
 se=one(source,'select e.* from Data_Engine e join List_UpgradeEngine u on e.EngineID=u.EngineID where u.Ordinal=? and u.IsStock=1',(source_car,))
 choice=one(target,'select * from List_UpgradeEngine where Ordinal=? and IsStock=1',(target_car,))
 current=one(target,'select * from Data_Engine where EngineID=?',(choice['EngineID'],))
 signature=lambda e:tuple(e[k] for k in ('ConfigID','CylinderID','AspirationID_Stock','VariableTimingID'))
 if signature(current)==signature(se):return dict(status='COMPATIBLE_EXISTING_ISOLATED_FAMILY',engine=current['EngineID'])
 if target.execute('select count(distinct Ordinal) from List_UpgradeEngine where EngineID=?',(current['EngineID'],)).fetchone()[0]!=1:
  raise ValueError('Existing target engine must be isolated before family replacement')
 donor=choose_compatible_donor(source,native,sc)
 engine=one(native,'select e.* from Data_Engine e join List_UpgradeEngine u on e.EngineID=u.EngineID where u.Ordinal=? and u.IsStock=1',(donor,))
 if signature(engine)!=signature(se):raise NotImplementedError('No compatible native variable-timing family')
 fresh=target.execute('select coalesce(max(EngineID),0)+1 from Data_Engine').fetchone()[0]
 old=engine['EngineID'];engine['EngineID']=fresh
 def insert(table,row):
  keys=columns(target,table)
  if set(keys)-set(row):raise ValueError('Native engine schema mismatch: '+table)
  target.execute('insert into "'+table+'"('+','.join('"'+k+'"' for k in keys)+') values('+','.join('?' for _ in keys)+')',[row[k] for k in keys])
 insert('Data_Engine',engine);counts={}
 for (table,) in native.execute("select name from sqlite_master where type='table' and name like 'List_UpgradeEngine%'").fetchall():
  cc=columns(native,table)
  if 'EngineID' not in cc or 'Ordinal' in cc:continue
  rows=native.execute('select * from "'+table+'" where EngineID=?',(old,)).fetchall()
  for r in rows:
   row=dict(r);row['EngineID']=fresh
   if 'Id' not in cc:raise ValueError('Unknown native engine component identity: '+table)
   row['Id']=target.execute('select coalesce(max(Id),0)+1 from "'+table+'"').fetchone()[0]
   insert(table,row)
  counts[table]=len(rows)
 target.execute('update List_UpgradeEngine set EngineID=? where Id=?',(fresh,choice['Id']))
 target.execute('update Data_Car set EngineConfigID=? where Id=?',(sc['EngineConfigID'],target_car))
 return dict(status='ISOLATED_NATIVE_ENGINE_FAMILY_CLONED',donorCar=donor,nativeEngine=old,engine=fresh,componentRows=counts,limits=['Native upgraded engine tiers retained as approximations; source stock calibration is applied separately.','Existing native engine swaps remain donor choices.'])
