"""Import isolated tyre dependencies for explicitly mapped, existing target choices."""
import sqlite3,math

def stage_tyres(source,target,source_car,target_car,selections):
 def columns(c,t):return [r[1] for r in c.execute('pragma table_info("'+t+'")')]
 def row(c,t,k,v):
  rows=c.execute('select * from "'+t+'" where "'+k+'"=?',(v,)).fetchall()
  if len(rows)!=1:raise ValueError('Missing/ambiguous dependency: '+t+':'+str(v))
  return dict(zip(columns(c,t),tuple(rows[0])))
 def fresh(t,k):return target.execute('select coalesce(max("'+k+'"),0)+1 from "'+t+'"').fetchone()[0]
 def insert(t,r):
  cc=columns(target,t)
  if any(isinstance(r[k],float) and not math.isfinite(r[k]) for k in cc):raise ValueError('Nonfinite tyre field')
  target.execute('insert into "'+t+'" ('+','.join('"'+k+'"' for k in cc)+') values('+','.join('?' for _ in cc)+')',[r[k] for k in cc])
 cache={};proof=[];parts=[];seen=set()
 def curve(t,k,sid):
  if (t,sid) in cache:return cache[t,sid]
  s=row(source,t,k,sid);r={f:s[f] for f in columns(target,t)};nid=fresh(t,k);cache[t,sid]=nid;r[k]=nid
  if t=='List_TireFrictionMultiCurve':
   for f in ('TireFrictionCurveID0','TireFrictionCurveID1'):r[f]=curve('List_TireFrictionCurve','FrictionCurveID',s[f])
  insert(t,r);proof.append(dict(table=t,source=sid,target=nid));return nid
 for selection in selections:
  level=int(selection['targetLevel'])
  if level in seen:raise ValueError('Duplicate target tyre level')
  seen.add(level)
  rr=target.execute('select Id,TireCompoundID from List_UpgradeTireCompound where Ordinal=? and Level=?',(target_car,level)).fetchall()
  if len(rr)!=1:raise ValueError('Target tyre level is missing/ambiguous; no menu guessed')
  part,template=rr[0];source_level=int(selection['sourceLevel'])
  query='select TireCompoundID from List_UpgradeTireCompound where Ordinal=? and Level=?'
  args=(source_car,source_level)
  if 'sourcePartID' in selection:
   query+=' AND Id=?';args+=(int(selection['sourcePartID']),)
  choices=source.execute(query,args).fetchall()
  if len(choices)!=1:raise ValueError('Source tyre choice is missing/ambiguous')
  sid=choices[0][0];s=row(source,'List_TireCompound','TireCompoundID',sid);r=row(target,'List_TireCompound','TireCompoundID',template)
  r.update({k:v for k,v in s.items() if k in columns(target,'List_TireCompound')});nid=fresh('List_TireCompound','TireCompoundID');r.update(TireCompoundID=nid,DisplayName='Import_'+str(target_car)+'_'+str(level))
  for f in columns(target,'List_TireCompound'):
   if f.startswith('FrictionMultiCurve') and f in s:r[f]=curve('List_TireFrictionMultiCurve','FrictionMultiCurveID',s[f])
   elif f.startswith('AffectCurve') and f in s:r[f]=curve('List_TireAffectCurve','AffectCurveID',s[f])
  insert('List_TireCompound',r)
  target.execute('update List_UpgradeTireCompound set TireCompoundID=? where Id=? and Ordinal=?',(nid,part,target_car))
  parts.append(dict(part=part,sourceCompound=sid,targetCompound=nid,unrepresentedFields=sorted(set(s)-set(columns(target,'List_TireCompound')))))
 return dict(status='ADAPTED_RUNTIME_UNVERIFIED',parts=parts,curveCopies=proof,limits=['Native surface handling/width/alignment retained; exact FH6 offroad/snow/carcass parity unsupported','Existing choices only; missing choices require explicit native menu and graphics integration'])
