"""Copy source showroom statistics; map class rating through semantic native class bands."""
import math,sqlite3
FIELDS=['EngineConfigID','CylinderID','AspirationTypeId','Displacement','SimPeakPower','SimPeakAngVel','SimPeakTorque','SimPeakTorqueAngVel','SimRedlineAngVel','SimTimeTo60MPH','SimTimeTo100MPH','SimTimeQuarterMile','SimTopSpeed','SimBrakeDistance100MPH','SimLatGees60MPH','SimLatGees120MPH','SimSpeedQuarterMile','SimBrakeDistance60MPH','HandlingRating','SpeedRating','AccelerationRating','BrakingRating','LaunchRating','Time:0-60-sec','Time:0-100-sec','QuarterMileTime-sec','QuarterMileSpeed-mph','TopSpeed-mph']
def adapt(s,t,sid,tid):
 s.row_factory=t.row_factory=sqlite3.Row
 a=dict(s.execute('select * from Data_Car where Id=?',(sid,)).fetchone());b=dict(t.execute('select * from Data_Car where Id=?',(tid,)).fetchone());v={k:a[k] for k in FIELDS if k in a and k in b}
 if any(isinstance(x,float) and not math.isfinite(x) for x in v.values()):raise ValueError('Nonfinite showroom statistics')
 policy=None
 if 'ClassID' in a and 'ClassID' in b:
  def bands(c):
   cols=[r[1]for r in c.execute('pragma table_info(CarClasses)')]
   rows=[dict(r)for r in c.execute('select * from CarClasses')]
   label=next(k for k in cols if any(isinstance(r[k],str) and r[k].startswith('CLASS_') for r in rows))
   # Verified schema exposes one real-valued upper performance boundary.
   limit=next(k for k in cols if 'REAL' in next(r[2]for r in c.execute('pragma table_info(CarClasses)')if r[1]==k) and all(isinstance(r[k],(int,float)) and 0<r[k]<2 for r in rows))
   return rows,cols[0],label,limit
  sr,sk,sl,sb=bands(s);tr,tk,tl,tb=bands(t);sc=next(r for r in sr if r[sk]==a['ClassID']);tc=next(r for r in tr if r[tl]==sc[sl]);lo=max([r[sb] for r in sr if r[sb]<sc[sb]]or[0]);native_lo=max([r[tb]for r in tr if r[tb]<tc[tb]]or[0]);fraction=(a['PerformanceIndex']-lo)/(sc[sb]-lo)
  if not 0<=fraction<=1:raise ValueError('Source performance index outside declared class')
  v.update(ClassID=tc[tk],PerformanceIndex=native_lo+fraction*(tc[tb]-native_lo));policy='Source class label retained; relative position mapped into native band. This is an approximation, not a simulated FH2 PI.'
 if v:t.execute('update Data_Car set '+','.join('"'+k+'"=?'for k in v)+' where Id=?',list(v.values())+[tid])
 return dict(fields=v,classPolicy=policy,limits='Source showroom statistics are cached source figures, not an FH2 physics benchmark.')
