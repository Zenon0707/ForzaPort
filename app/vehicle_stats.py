"""Copy source showroom statistics; map class rating through semantic native class bands."""
import math,sqlite3
FIELDS=['EngineConfigID','CylinderID','AspirationTypeId','Displacement','SimPeakPower','SimPeakAngVel','SimPeakTorque','SimPeakTorqueAngVel','SimRedlineAngVel','SimTimeTo60MPH','SimTimeTo100MPH','SimTimeQuarterMile','SimTopSpeed','SimBrakeDistance100MPH','SimLatGees60MPH','SimLatGees120MPH','SimSpeedQuarterMile','SimBrakeDistance60MPH','HandlingRating','SpeedRating','AccelerationRating','BrakingRating','LaunchRating','Time:0-60-sec','Time:0-100-sec','QuarterMileTime-sec','QuarterMileSpeed-mph','TopSpeed-mph']
def adapt(s,t,sid,tid):
 s.row_factory=t.row_factory=sqlite3.Row
 a=dict(s.execute('select * from Data_Car where Id=?',(sid,)).fetchone());b=dict(t.execute('select * from Data_Car where Id=?',(tid,)).fetchone());v={k:a[k] for k in FIELDS if k in a and k in b}
 cylinder_policy=None
 if 'CylinderID' in v:
  sc=s.execute('SELECT Number,Rotors FROM List_Cylinders WHERE CylinderID=?',(a['CylinderID'],)).fetchall()
  if len(sc)!=1:raise ValueError('Unique source showroom cylinder metadata required')
  hits=t.execute('SELECT CylinderID FROM List_Cylinders WHERE Number=? AND Rotors=?',tuple(sc[0])).fetchall()
  if len(hits)>1:raise ValueError('Ambiguous native showroom cylinder metadata')
  v['CylinderID']=hits[0][0] if hits else b['CylinderID']
  cylinder_policy=dict(sourceCylinderID=a['CylinderID'],sourceCount=sc[0][0],sourceRotors=sc[0][1],targetCylinderID=v['CylinderID'],status='SEMANTIC_MATCH' if hits else 'NATIVE_CYLINDER_FALLBACK')
 if any(isinstance(x,float) and not math.isfinite(x) for x in v.values()):raise ValueError('Nonfinite showroom statistics')
 policy=None;translated=None
 if 'ClassID' in a and 'ClassID' in b:
  from pi_diagnostics import classes,translate
  translated=translate(classes(s),classes(t),a['ClassID'],a['PerformanceIndex'],a.get('PI'))
  v.update(ClassID=translated['classId'],PerformanceIndex=translated['rawPI']);policy=translated['policy']
 if v:t.execute('update Data_Car set '+','.join('"'+k+'"=?'for k in v)+' where Id=?',list(v.values())+[tid])
 return dict(fields=v,cylinderPolicy=cylinder_policy,classPolicy=policy,piProvenance=dict(source=dict(classId=a.get('ClassID'),rawPI=a.get('PerformanceIndex'),cachedDisplayPI=a.get('PI')),nativeBefore=dict(classId=b.get('ClassID'),rawPI=b.get('PerformanceIndex'),cachedDisplayPI=b.get('PI')),translatedCatalogue=translated,runtimeCalculatedRawPI=None),limits='Source showroom statistics are cached source figures, not an FH2 physics benchmark. Runtime owned-car PI remains unmeasured.')
