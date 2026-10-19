"""Copy stock clutch timing without inventing a friction-to-torque conversion."""
import math

def adapt(s,t,source_drive,target_drive):
 table='List_UpgradeDrivetrainClutch'
 exists=lambda c:c.execute("select count(*) from sqlite_master where type='table' and name=?",(table,)).fetchone()[0]
 if not exists(s) and not exists(t):return dict(status='NO_CLUTCH_TABLES')
 if not exists(s) or not exists(t):raise ValueError('Clutch schema missing')
 sr=s.execute('select Id,ClutchInTime,ClutchOutTime from '+table+' where DrivetrainID=? and IsStock=1',(source_drive,)).fetchall()
 tr=t.execute('select Id from '+table+' where DrivetrainID=? and IsStock=1',(target_drive,)).fetchall()
 if len(sr)!=1 or len(tr)!=1:raise ValueError('Ambiguous stock clutch')
 _,inside,outside=sr[0]
 if any(not math.isfinite(v) or not 0<=v<=5 for v in [inside,outside]):raise ValueError('Clutch time out of range')
 t.execute('update '+table+' set ClutchInTime=?,ClutchOutTime=? where Id=?',(inside,outside,tr[0][0]))
 return dict(status='SOURCE_STOCK_CLUTCH_TIMES',clutchIn=inside,clutchOut=outside,limits='Native ClutchMaxTorque retained; source ClutchFriction is a different quantity. RequiresClutchWhenShifting has no native database column.')
