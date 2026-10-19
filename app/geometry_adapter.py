"""Stock mass/centre of mass and native offsets; report unsupported spacer/rear-steer choices."""
import math
from stock_adapter import columns,one

def adapt(s,t,sid,tid,sbody,tbody):
 tables=lambda c:{r[0] for r in c.execute("select name from sqlite_master where type='table'")}
 st,tt=tables(s),tables(t);report={}
 if 'List_UpgradeCarBodyWeight' in st and 'List_UpgradeCarBodyWeight' in tt:
  src=one(s,'select * from List_UpgradeCarBodyWeight where CarBodyId=? and IsStock=1',(sbody,))
  dst=one(t,'select * from List_UpgradeCarBodyWeight where CarBodyId=? and IsStock=1',(tbody,))
  fields=['Mass','InitialMass','CMHeight','CMBackFront','CMLeftRight','BlockDimX','BlockDimY','BlockDimZ','YawOverride']
  vals={k:src[k] for k in fields if k in columns(t,'List_UpgradeCarBodyWeight') and k in src}
  if any(not math.isfinite(v) for v in vals.values()) or not 0<src['CMBackFront']<1 or not 50<src['Mass']<20000:raise ValueError('Unproven mass/centre-of-mass range')
  t.execute('update List_UpgradeCarBodyWeight set '+','.join('"'+k+'"=?' for k in vals)+' where Id=?',list(vals.values())+[dst['Id']])
  report['mass']=dict(source=vals,targetPart=dst['Id'],limits='Stock mass and centre of mass copied; upgraded weight stages retain native values.')
 if 'CarTrackOffsets' in st and 'CarTrackOffsets' in tt:
  rows=s.execute('select * from CarTrackOffsets where Id=?',(sid,)).fetchall()
  if len(rows)>1:raise ValueError('Ambiguous source track offsets')
  keys=['FrontOffset','RearOffset','UpgradeFrontOffset','UpgradeRearOffset']
  vals={k:dict(rows[0])[k] if rows else 0.0 for k in keys}
  if any(not math.isfinite(v) or abs(v)>.5 for v in vals.values()):raise ValueError('Unproven track offset range')
  t.execute('insert or replace into CarTrackOffsets(Id,'+','.join(keys)+') values(?,?,?,?,?)',[tid]+list(vals.values()))
  report['nativeOffsets']=dict(values=vals,sourceRowPresent=bool(rows),limits='An absent source override means zero offsets; donor overrides are not inherited.')
 choices={}
 for side in ['Front','Rear']:
  table='List_UpgradeCarBodyTrackSpacing'+side
  if table in st:choices[side]=[dict(r) for r in s.execute('select Level,IsStock,Spacing,Price from '+table+' where CarBodyId=? order by Level',(sbody,))]
 report['spacers']=dict(status='REPORTED_NOT_SELECTABLE_IN_FH2',choices=choices,reason='FH2 lacks the separate source spacer upgrade tables/menu types. Native offsets do not reproduce selectable source tiers.')
 table='List_UpgradeSpringDamper'
 if table in st and 'RearSteeringSettingsID' in columns(s,table):
  ids={r[0] for r in s.execute('select RearSteeringSettingsID from '+table+' where Ordinal=? and IsStock=1',(sid,))}
  profiles=[one(s,'select * from List_RearSteeringSettings where Id=?',(i,)) for i in sorted(ids) if i]
  report['rearSteering']=dict(status='SOURCE_PROFILE_REPORTED_NATIVE_SUPPORT_UNCONFIRMED' if profiles else 'NO_SOURCE_STOCK_REAR_STEERING',profiles=profiles,reason='FH2 database has no rear-steering profile table or suspension link; no runtime emulation applied.')
 return report
