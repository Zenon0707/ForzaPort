"""Narrow database audit for showroom/palette repair and a documented orphan motor recovery."""
from collections import Counter
import sqlite3,math
from vehicle_stats import FIELDS

def audit(before,after,cars,recovery):
 before.row_factory=after.row_factory=sqlite3.Row
 allowed_car=set(FIELDS+['ClassID','PerformanceIndex','Thumbnail'])
 old,new,cid=recovery['from'],recovery['to'],recovery['car']
 if cid not in cars or old==new:raise ValueError('Invalid recovery identity')
 owners=before.execute('select Ordinal from List_UpgradeMotor where MotorID=?',(old,)).fetchall()
 if [tuple(r)for r in owners]!=[(cid,)]:raise ValueError('Current motor is not isolated')
 if before.execute('select 1 from List_UpgradeMotor where MotorID=?',(new,)).fetchone():raise ValueError('Historical motor is still owned')
 if not before.execute('select 1 from List_UpgradeMotorParts where MotorID=?',(new,)).fetchone():raise ValueError('Historical motor parts missing')
 changed={}
 for (table,)in before.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
  a=[dict(r)for r in before.execute('select * from "'+table+'"')];b=[dict(r)for r in after.execute('select * from "'+table+'"')]
  if table=='Combo_Colors':
   a=[r for r in a if r['Ordinal']not in cars];b=[r for r in b if r['Ordinal']not in cars]
   for car in cars:
    rows=after.execute('select Sequence from Combo_Colors where Ordinal=? order by Sequence',(car,)).fetchall()
    if [r[0]for r in rows]!=list(range(1,len(rows)+1)) or not rows:raise ValueError('Palette sequence/count invalid')
  elif table=='List_TorqueCurve':
   if Counter(tuple(r.values())for r in a)-Counter(tuple(r.values())for r in b):raise ValueError('Existing torque curve changed')
   continue
  else:
   key='MotorID'if table=='Data_Motor'else'Id'
   for r in a:
    fields=None
    if table=='Data_Car'and r['Id']in cars:fields=allowed_car
    elif table=='Data_Motor'and r['MotorID']==new:fields=set(r)-{'MotorID','MediaName'}
    elif table=='List_UpgradeMotor'and r['Ordinal']==cid and r['IsStock']:
     fields={'MotorID'}
     row=next(x for x in b if x['Id']==r['Id'])
     if r['MotorID']!=old or row['MotorID']!=new:raise ValueError('Unexpected motor recovery')
    if fields:
     matches=[x for x in b if x[key]==r[key]]
     if len(matches)!=1:raise ValueError('Repair identity changed')
     replacement=matches[0]
     if any(k not in fields and r[k]!=replacement[k] for k in r):raise ValueError('Repair crossed field scope')
     if any(isinstance(v,float)and not math.isfinite(v)for v in replacement.values()):raise ValueError('Nonfinite repair value')
     for k in fields:
      if k in r:replacement[k]=r[k]
  if Counter(tuple(r.values())for r in a)!=Counter(tuple(r.values())for r in b):raise ValueError('Unrelated repair data changed: '+table)
 return {'status':'SCOPED_REPAIR_AUDIT_PASSED','cars':cars,'motorRecovery':recovery}
