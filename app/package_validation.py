"""Fail closed on package ownership, archive mismatch and adapted tyre dependencies."""
from pathlib import Path
import json,sqlite3,zipfile,hashlib,re
from contextlib import closing

def validate(package):
 package=Path(package);meta=json.loads((package/'package.json').read_text());media=meta['newMedia'];cid=meta['newCarId'];files=package/'files'
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid media identity')
 if meta.get('automaticBuildState') not in (None,'COMPLETE'):raise ValueError('Incomplete automatic source build')
 if meta.get('adapterBuildState')=='INCOMPLETE':raise ValueError('Incomplete adapter build')
 rows=json.loads((package/'payload.json').read_text());seen=set()
 for r in rows:
  rel=Path(r['path']);key=r['path'].replace('\\','/').lower();p=files/rel
  if rel.is_absolute() or '..' in rel.parts or ':' in key or not p.resolve().is_relative_to(files.resolve()):raise ValueError('Unsafe package path')
  if key in seen:raise ValueError('Duplicate case-insensitive payload path')
  seen.add(key)
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256'] or p.stat().st_size!=r['size']:raise ValueError('Payload mismatch: '+r['path'])
 actual={p.relative_to(files).as_posix().lower() for p in files.rglob('*') if p.is_file()}
 if actual!=seen:raise ValueError('Unsealed package files')
 own=files/'mediapc/cars'/media.lower();archive=files/'mediapc/cars'/(media+'.zip')
 if not own.is_dir() or not archive.is_file():raise ValueError('Own car folder/archive missing')
 loose={p.relative_to(own).as_posix().lower():p for p in own.rglob('*') if p.is_file()}
 if len(loose)!=sum(p.is_file() for p in own.rglob('*')):raise ValueError('Duplicate own asset casing')
 with zipfile.ZipFile(archive) as z:
  names=z.namelist()
  if len({n.lower() for n in names})!=len(names):raise ValueError('Duplicate archive asset')
  if any(Path(n).is_absolute() or '..' in Path(n).parts or ':' in n or '\\' in n for n in names):raise ValueError('Unsafe archive member')
  archived={n.lower():n for n in names if not n.endswith('/')}
  if set(archived)!=set(loose):raise ValueError('Loose/archive file set differs')
  for key,p in loose.items():
   if z.read(archived[key])!=p.read_bytes():raise ValueError('Loose/archive bytes differ: '+key)
 if (media+'.carbin').lower() not in loose:raise ValueError('Own scene missing')
 # Check text UI and explicit own-car paths embedded as ASCII strings in assets.
 missing=[];donor_refs=set();prefix='cars/'+media.lower()+'/'
 for key,p in loose.items():
  if p.suffix.lower() not in ('.xaml','.xml','.modelbin','.materialbin','.carbin'):continue
  for match in re.finditer(rb'game:[\\/]+media[\\/]+cars[\\/]+[^\x00-\x20"<>]{1,1000}?\.(?:swatchbin|modelbin|materialbin|carbin|png|xml|xaml)',p.read_bytes(),re.I):
   ref=match.group().decode('ascii',errors='ignore').replace('\\','/').lower();ref=re.sub('/+','/',ref)
   marker=ref.find(prefix)
   if marker>=0:
    rel=ref[marker+len(prefix):]
    if rel not in loose and str(Path(rel).with_suffix('.swatchbin')).replace('\\','/') not in loose:missing.append(rel)
   elif '/cars/_library/' not in ref:donor_refs.add(ref)
 if missing:raise ValueError('Missing own asset references: '+str(sorted(set(missing))))
 allowed_external={meta.get('donorMedia','').lower()}
 unexpected=[ref for ref in donor_refs if ref.split('/cars/',1)[1].split('/',1)[0] not in allowed_external]
 if unexpected:raise ValueError('Undeclared external car dependency: '+str(sorted(unexpected)))
 if meta.get('packageFormat')=='incremental-car-v1':
  from registration_delta import load,validate_delta
  delta=load(package);validate_delta(delta)
  from experimental_steering import validate as validate_steering
  validate_steering(own,meta.get('experimentalSteering'),cid,[r['Id'] for r in delta['rows'].get('List_UpgradeSpringDamper',[]) if r['Ordinal']==cid],files/'mediapc/cars'/(media.lower()+'.fpsteering'))
  for row in rows:
   if row['path'].replace('\\','/').lower().startswith('mediapc/cars/'):
    from model_contract import validate_payload_model
    validate_payload_model(files/row['path'])
  return dict(status='DELTA_ASSETS_VALIDATED_RECIPIENT_REBASE_REQUIRED',payloadFiles=len(rows),ownAssets=len(loose),runtimeVerified=False)
 db=files/'mediapc/stripped/gamedbRC.slt';tyres=0
 with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
  if c.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity failed')
  if c.execute('select MediaName from Data_Car where Id=?',(cid,)).fetchall()!=[(media,)]:raise ValueError('Database identity differs')
  from experimental_steering import validate as validate_steering
  validate_steering(own,meta.get('experimentalSteering'),cid,[r[0] for r in c.execute('select Id from List_UpgradeSpringDamper where Ordinal=?',(cid,))] if meta.get('experimentalSteering') else [],files/'mediapc/cars'/(media.lower()+'.fpsteering'))
  from conversion_contracts import audit as audit_contracts
  audit_contracts(meta,c,files/'mediapc/cars'/media.lower())
  tables={r[0] for r in c.execute("select name from sqlite_master where type='table'")}
  if meta.get('automaticStock') or meta.get('stockUpdates') or meta.get('requiredGeometry'):
   targets=[(cid,media)]+[(r['targetCar'],r['targetMedia']) for r in meta.get('stockUpdates',[])]
   if len({r[0] for r in targets})!=len(targets):raise ValueError('Duplicate automatic stock target')
   for target_id,target_media in targets:
    if c.execute('select MediaName from Data_Car where Id=?',(target_id,)).fetchall()!=[(target_media,)]:raise ValueError('Automatic stock target identity differs')
    for table in ['List_UpgradeCarBody','List_UpgradeDrivetrain']:
     if c.execute('select count(*) from '+table+' where Ordinal=? and IsStock=1',(target_id,)).fetchone()[0]!=1:raise ValueError('Automatic stock owner missing/ambiguous: '+table)
    count=sum(c.execute('select count(*) from '+table+' where Ordinal=? and IsStock=1',(target_id,)).fetchone()[0] for table in ['List_UpgradeEngine','List_UpgradeMotor'])
    if count!=1:raise ValueError('Automatic stock engine/motor owner missing/ambiguous')
   calibrations=[]
   if meta.get('requiredGeometry'):calibrations.append((cid,meta['requiredGeometry']['physics']))
   elif meta.get('automaticStock'):calibrations.append((cid,meta['automaticStock'].get('geometry',{})))
   calibrations.extend((r['targetCar'],r['stock'].get('geometry',{})) for r in meta.get('stockUpdates',[]))
   for target_id,geometry in calibrations:
    mass=geometry.get('mass')
    if not mass:raise ValueError('Stock physics mass report missing')
    body=c.execute('select CarBodyID from List_UpgradeCarBody where Ordinal=? and IsStock=1',(target_id,)).fetchone()[0]
    fields=list(mass['source']);values=c.execute('select '+','.join('"'+k+'"' for k in fields)+' from List_UpgradeCarBodyWeight where CarBodyId=? and IsStock=1',(body,)).fetchall()
    if len(values)!=1 or tuple(mass['source'][k] for k in fields)!=values[0]:raise ValueError('Stock physics mass/centre of mass differs from source report')
  for table,typ in [('List_UpgradeTireCompound',21),('List_UpgradeSpringDamper',13)]:
   if table not in tables:continue
   parts=c.execute('select Id,Level,IsStock from '+table+' where Ordinal=?',(cid,)).fetchall()
   if len({r[0] for r in parts})!=len(parts):raise ValueError('Duplicate own part IDs')
   for part,level,stock in parts:
    if c.execute('select count(*) from Upgrades where cast(TypeId as int)=? and Level=?',(typ,0 if stock else level)).fetchone()[0]!=1:raise ValueError('Missing/ambiguous upgrade menu for part '+str(part))
  if 'List_UpgradeTireCompound' in tables:
   c.row_factory=sqlite3.Row
   for p in c.execute('select TireCompoundID from List_UpgradeTireCompound where Ordinal=?',(cid,)):
    compounds=c.execute('select * from List_TireCompound where TireCompoundID=?',(p[0],)).fetchall()
    if len(compounds)!=1:raise ValueError('Missing/duplicate tyre compound')
    for key,value in dict(compounds[0]).items():
     if key.startswith('FrictionMultiCurve'):
      curves=c.execute('select * from List_TireFrictionMultiCurve where FrictionMultiCurveID=?',(value,)).fetchall()
      if len(curves)!=1:raise ValueError('Missing/duplicate tyre multi-curve')
      for f in ('TireFrictionCurveID0','TireFrictionCurveID1'):
       if c.execute('select count(*) from List_TireFrictionCurve where FrictionCurveID=?',(curves[0][f],)).fetchone()[0]!=1:raise ValueError('Missing tyre curve edge')
     elif key.startswith('AffectCurve'):
      if c.execute('select count(*) from List_TireAffectCurve where AffectCurveID=?',(value,)).fetchone()[0]!=1:raise ValueError('Missing tyre affect curve')
    tyres+=1
 from model_contract import validate_payload_model
 for row in rows:
  if row['path'].replace('\\','/').lower().startswith('mediapc/cars/'):validate_payload_model(files/row['path'])
 return dict(status='STATIC_VALIDATION_PASSED_RUNTIME_UNVERIFIED',payloadFiles=len(rows),ownAssets=len(loose),tyreChoices=tyres,externalCarReferences=sorted(donor_refs),donorCarryovers=sorted(donor_refs),limits=['Binary scene/material parsing and source-model fidelity require ModelProbe and runtime checks','External/native library references are reported, not claimed to be source conversions'])
