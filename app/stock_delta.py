"""Prove existing-row changes are restricted to declared cars and isolated stock owners."""
from collections import Counter
import sqlite3

def audit(before,after,car_ids):
 ids=set(car_ids);before.row_factory=after.row_factory=sqlite3.Row
 def owners(table,key):
  marks=','.join('?' for _ in ids)
  return {r[0] for r in before.execute('select '+key+' from '+table+' where IsStock=1 and Ordinal in ('+marks+')',sorted(ids))}
 bodies=owners('List_UpgradeCarBody','CarBodyID');engines=owners('List_UpgradeEngine','EngineID');motors=owners('List_UpgradeMotor','MotorID');drives=owners('List_UpgradeDrivetrain','DrivetrainID')
 def permitted(table,row):
  if table in ('Data_Car','CarTrackOffsets'):return row['Id'] in ids
  if table=='Data_CarBody':return row['Id'] in bodies
  if table=='List_UpgradeCarBodyWeight':return row['CarBodyId'] in bodies and row['IsStock']==1
  if table=='Data_Engine':return row['EngineID'] in engines
  if table=='Data_Motor':return row['MotorID'] in motors
  if table=='Data_Drivetrain':return row['DrivetrainID'] in drives
  if table in ('List_UpgradeEngine','List_UpgradeMotor','List_UpgradeDrivetrain'):return row['Ordinal'] in ids and row['IsStock']==1
  if table in ('List_UpgradeDrivetrainTransmission','List_UpgradeDrivetrainClutch'):return row['DrivetrainID'] in drives and row['IsStock']==1
  if table.startswith('List_UpgradeEngine') and 'Ordinal' not in row.keys() and 'EngineID' in row.keys():return row['EngineID'] in engines and row['IsStock']==1
  return False
 changed={}
 for (table,) in before.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
  rows=before.execute('select * from "'+table+'"').fetchall();remaining=Counter(tuple(r) for r in after.execute('select * from "'+table+'"'))
  for row in rows:
   key=tuple(row)
   if remaining[key]:remaining[key]-=1;continue
   if not permitted(table,row):raise ValueError('Unrelated original row modified/deleted: '+table)
   changed[table]=changed.get(table,0)+1
 for cid in ids:
  for table in ['List_UpgradeCarBody','List_UpgradeDrivetrain']:
   if after.execute('select count(*) from '+table+' where Ordinal=? and IsStock=1',(cid,)).fetchone()[0]!=1:raise ValueError('Stock owner lost: '+table)
  count=sum(after.execute('select count(*) from '+table+' where Ordinal=? and IsStock=1',(cid,)).fetchone()[0] for table in ['List_UpgradeEngine','List_UpgradeMotor'])
  if count!=1:raise ValueError('Stock engine/motor identity lost')
 return dict(status='UNRELATED_ORIGINAL_ROWS_PRESERVED',targetCars=sorted(ids),changedExistingRows=changed,limits='New additive rows are retained; runtime physics is not validated.')
