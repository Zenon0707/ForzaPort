"""Versioned additive FH2 registration. No recipient database snapshot is shipped.

Relationships missing from FH2's SQL declarations are explicit below. Unknown
schemas/modified baseline rows fail closed instead of guessing integer references.
"""
from collections import Counter
from contextlib import closing
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import zipfile
from string_table_codec import read, add, hash16

DB = 'mediapc/stripped/gamedbRC.slt'
LOCALES = ['mediapc/stripped/stringtables/'+n+'.zip' for n in ('EN','GB')]
VERSION = 1

def qi(value):return '"'+value.replace('"','""')+'"'
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def connect(path):return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
def schema(db):
    return {r[0]:r[1] for r in db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")}
def info(db,table):return list(db.execute('PRAGMA table_info('+qi(table)+')'))
def key(db,table):
    p=[r[1] for r in info(db,table) if r[5]]
    if len(p)==1:return p[0]
    if not p and table=='CarPartPositions':return 'ID'
    raise ValueError('Registration requires a supported single identity: '+table)
def rows(db,table):
    names=[r[1] for r in info(db,table)]
    return [dict(zip(names,r)) for r in db.execute('SELECT * FROM '+qi(table))]
def counter(db,table):return Counter(tuple(r.values()) for r in rows(db,table))

def links(db,table):
    """Native FK declarations plus reviewed FH2 relationships, never value matching."""
    cols={r[1].lower():r[1] for r in info(db,table)};tables=schema(db);result={}
    for r in db.execute('PRAGMA foreign_key_list('+qi(table)+')'):
        if r[1]!=0:raise ValueError('Composite foreign key requires adapter: '+table)
        result[r[3]]=(r[2],r[4] or key(db,r[2]))
    def edge(column,target,target_key):
        if column.lower() in cols and target in tables:result[cols[column.lower()]]=(target,target_key)
    if table in ('Data_Car','CameraOverrides','CarExceptions','Data_Car_Buckets','CarTrackOffsets'):
        edge({'Data_Car':'Id','CarTrackOffsets':'Id','CarExceptions':'CarID'}.get(table,'CarId'),'Data_Car','Id')
    if table.startswith('List_') or table in ('Combo_Colors','CarPartPositions'):edge('Ordinal','Data_Car','Id')
    if table=='Data_Car':
        for c,t,k in [('ModelId','Data_Car','Id'),('StockWheelID','List_Wheels','ID'),('MakeID','List_CarMake','ID')]:edge(c,t,k)
        edge('ClassID','CarClasses','Id')
    edge('CarBucket','CarBuckets','Id')
    edge('CountryID','List_Country','CountryID')
    edge('ColorClassId','List_ColorClass','ColorClassId')
    for c,t,k in [('CarBodyID','Data_CarBody','Id'),('EngineID','Data_Engine','EngineID'),('MotorID','Data_Motor','MotorID'),('DrivetrainID','Data_Drivetrain','DrivetrainID'),('AntiSwayPhysicsID','List_AntiSwayPhysics','AntiSwayPhysicsID'),('FrontSpringDamperPhysicsID','List_SpringDamperPhysics','SpringDamperPhysicsID'),('RearSpringDamperPhysicsID','List_SpringDamperPhysics','SpringDamperPhysicsID'),('AeroPhysicsID','List_AeroPhysics','AeroPhysicsID'),('TireCompoundID','List_TireCompound','TireCompoundID'),('WheelID','List_Wheels','ID'),('TorqueCurveFullThrottleID','List_TorqueCurve','TorqueCurveID')]:
        if table!=t:edge(c,t,k)
    if table=='List_TireCompound':
        for c in cols.values():
            if c.startswith('FrictionMultiCurve'):edge(c,'List_TireFrictionMultiCurve','FrictionMultiCurveID')
            if c.startswith('AffectCurve'):edge(c,'List_TireAffectCurve','AffectCurveID')
    return result

def effective(mount,relative):
    if relative in LOCALES and (Path(mount)/'mediapc/zipmanifest.xml').is_file():
        native=Path(mount)/relative.replace('mediapc/','media/',1)
        overlay=Path(mount)/relative
        if native.is_file():
            if overlay.is_file() and digest(overlay)!=digest(native):
                raise ValueError('Localization overlay differs from manifest physical archive; use the owning receipt Undo before another import')
            return native
    path=Path(mount)/relative
    return path if path.is_file() else Path(mount)/relative.replace('mediapc/','media/',1)

def locale_delta(before,after):
    changes={}
    with zipfile.ZipFile(before) as a,zipfile.ZipFile(after) as b:
        if set(a.namelist())!=set(b.namelist()):raise ValueError('Locale member set changed')
        for name in a.namelist():
            x,y=a.read(name),b.read(name)
            if x==y:continue
            old,new=read(x),read(y)
            if any(new['values'].get(k)!=v or new['names'].get(k)!=old['names'][k] for k,v in old['values'].items()):raise ValueError('Existing locale changed: '+name)
            changes[name]={new['names'][k]:v for k,v in new['values'].items() if k not in old['values']}
    return changes

def seal(package,baseline,mount):
    """Extract only additive rows/strings from the completed staged conversion."""
    package=Path(package);meta=json.loads((package/'package.json').read_text());files=package/'files'
    if meta.get('operation') not in (None,'new-import'):raise ValueError('Only new-car packages support incremental registration')
    with closing(connect(baseline)) as a,closing(connect(files/DB)) as b:
        if schema(a)!=schema(b):raise ValueError('Conversion changed database schema')
        added={};relationships={};requirements={}
        for table in schema(a):
            old,new=counter(a,table),counter(b,table)
            if old-new:raise ValueError('Conversion changed unrelated baseline rows: '+table)
            extra=new-old
            if extra:
                names=[r[1] for r in info(a,table)]
                added[table]=[dict(zip(names,r)) for r,n in extra.items() for _ in range(n)]
                key(a,table);relationships[table]=links(a,table)
        if len(added.get('Data_Car',[]))!=1:raise ValueError('Delta must add exactly one vehicle')
        # Native dependencies are semantic rows, not the sender's complete DB.
        for table,items in added.items():
            for row in items:
                for col,(target,pk) in relationships[table].items():
                    value=row[col]
                    if any(r[pk]==value for r in added.get(target,[])):continue
                    hits=[r for r in rows(a,target) if r[pk]==value]
                    if len(hits)==1:requirements.setdefault(target,{})[str(value)]=hits[0]
                    elif value not in (None,0,-1):raise ValueError('Unresolved registration edge: '+table+'.'+col)
        delta=dict(version=VERSION,schema=schema(a),rows=added,keys={t:key(a,t) for t in added},links=relationships,
                   requiredRows=requirements,source=meta.get('sourceCar') or {'mediaName':meta.get('sourceProbe') or meta['newMedia']},
                   mediaName=meta['newMedia'],carId=meta['newCarId'],strings={})
    delta['source']=dict(delta['source']);delta['source'].setdefault('sourceGame','FH6')
    source_archive=Path(meta['sourceProbe']) if meta.get('sourceProbe') else None
    if source_archive and source_archive.is_file():delta['source']['archiveSHA256']=digest(source_archive)
    delta['gameCompatibility']={'contentVersion':'Anthem_1.0.0.64_x64__8wekyb3d8bbwe','policy':'Exact supported SQL schema and native dependency hashes; gameplay remains unverified'}
    for relative in LOCALES:
        if (files/relative).is_file():delta['strings'][relative]=locale_delta(effective(mount,relative),files/relative)
    # Only native resources are immutable dependencies. Recipient locale/DB are rebased.
    delta['nativeFiles']=[r for r in meta.get('dependencyFiles',[]) if r['path'].startswith('media/') and r['path'] not in [DB.replace('mediapc/','media/'),*[p.replace('mediapc/','media/') for p in LOCALES]]]
    raw=json.dumps(delta,indent=2,allow_nan=False).encode('utf-8');(package/'registration-delta.json').write_bytes(raw)
    meta['registrationDelta']={'version':VERSION,'sha256':hashlib.sha256(raw).hexdigest()}
    for relative in [DB,*LOCALES]:(files/relative).unlink(missing_ok=True)
    (package/'registration/gamedbRC.staged.slt').unlink(missing_ok=True)
    meta['packageFormat']='incremental-car-v1';meta['sourceCar']=delta['source']
    (package/'package.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    reseal(package)
    return delta

def reseal(package):
    package=Path(package);files=package/'files'
    (package/'payload.json').write_text(json.dumps([dict(path=p.relative_to(files).as_posix(),sha256=digest(p),size=p.stat().st_size) for p in sorted(files.rglob('*')) if p.is_file()],indent=2))

def load(package):
    package=Path(package);meta=json.loads((package/'package.json').read_text());path=package/'registration-delta.json'
    if digest(path)!=meta['registrationDelta']['sha256']:raise ValueError('Registration delta integrity mismatch')
    d=json.loads(path.read_text(encoding='utf-8'))
    if d['version']!=VERSION or d['mediaName']!=meta['newMedia'] or d['carId']!=meta['newCarId']:raise ValueError('Unsupported/mismatched registration delta')
    if (package/'files'/DB).exists():raise ValueError('Portable package must not contain a database')
    return d

def validate_delta(delta):
    if delta.get('version')!=VERSION or len(delta.get('rows',{}).get('Data_Car',[]))!=1:raise ValueError('Unsupported single-car registration delta')
    car=delta['rows']['Data_Car'][0]
    if car['Id']!=delta['carId'] or car['MediaName']!=delta['mediaName']:raise ValueError('Delta car identity differs')
    if set(delta['rows'])!=set(delta['keys']) or set(delta['rows'])!=set(delta['links']):raise ValueError('Incomplete namespace manifest')
    for table,items in delta['rows'].items():
        pk=delta['keys'][table]
        if table!='CarPartPositions' and len({r[pk] for r in items})!=len(items):raise ValueError('Duplicate delta identities')
        if table!='CarPartPositions' and len({json.dumps(r,sort_keys=True) for r in items})!=len(items):raise ValueError('Duplicate complete registration rows')
        if table not in delta['schema']:raise ValueError('Unknown registration table')

def apply_database(delta,current,destination,string_tokens=None,reserved_ids=None):
    """Allocate every owned namespace, then append within one SQLite transaction."""
    validate_delta(delta)
    with closing(connect(current)) as src,closing(sqlite3.connect(destination)) as dst:
        if schema(src)!=delta['schema']:raise ValueError('Unsupported recipient database schema/version')
        if src.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Recipient database integrity failed')
        if src.execute('SELECT 1 FROM Data_Car WHERE lower(MediaName)=lower(?)',(delta['mediaName'],)).fetchone():raise ValueError('Vehicle media identity already installed; duplicate refused')
        # Validate manifest links against the installed schema, not arbitrary SQL supplied by a package.
        for t,items in delta['rows'].items():
            if key(src,t)!=delta['keys'][t] or {k:list(v) for k,v in links(src,t).items()}!=delta['links'][t]:raise ValueError('Unsupported registration relationship manifest: '+t)
            if any(set(r)!={i[1] for i in info(src,t)} for r in items):raise ValueError('Registration row columns differ: '+t)
        src.backup(dst);maps={};skip=set();native_maps={}
        for table,required in delta['requiredRows'].items():
            pk=key(src,table)
            for value,row in required.items():
                if table=='List_CarMake':
                    matches=[r for r in rows(src,table) if r['ManufacturerCode'].casefold()==row['ManufacturerCode'].casefold()]
                    if len(matches)!=1:raise ValueError('Required manufacturer unavailable/ambiguous')
                    native_maps.setdefault(table,{})[value]=matches[0][pk]
                elif row not in rows(src,table):raise ValueError('Required native database resource changed: '+table+':'+value)
        for table,items in delta['rows'].items():
            pk=delta['keys'][table];values=[r[pk] for r in rows(src,table)]
            if any(not isinstance(v,int) for v in values+[r[pk] for r in items]):raise ValueError('Noninteger identity requires adapter: '+table)
            reserved=list((reserved_ids or {}).get(table,[]))
            if any(type(v) is not int or v<0 for v in reserved):raise ValueError('Invalid reserved identity namespace')
            start=max(values+reserved+[0])+1;maps[table]={}
            for row in items:
                old=row[pk]
                if str(old) in maps[table]:
                    if table=='CarPartPositions':continue
                    raise ValueError('Duplicate delta identity: '+table)
                if table=='List_CarMake':
                    matches=[r for r in rows(src,table) if r['ManufacturerCode'].casefold()==row['ManufacturerCode'].casefold()]
                    if len(matches)>1:raise ValueError('Ambiguous manufacturer code')
                    if matches:
                        if 'CountryID' in row and matches[0]['CountryID']!=row['CountryID']:raise ValueError('Existing manufacturer country differs')
                        maps[table][str(old)]=matches[0][pk];skip.add((table,old));continue
                maps[table][str(old)]=start;start+=1
        inserted={};fk_before=Counter(src.execute('PRAGMA foreign_key_check'));before={t:counter(src,t) for t in schema(src)}
        with dst:
            for table,items in delta['rows'].items():
                pk=delta['keys'][table]
                for original in items:
                    if (table,original[pk]) in skip:continue
                    row=original.copy();row[pk]=maps[table][str(row[pk])]
                    for col,(target,k) in delta['links'][table].items():
                        value=original[col];row[col]=maps.get(target,{}).get(str(value),native_maps.get(target,{}).get(str(value),value))
                    for col,value in row.items():
                        if isinstance(value,str) and string_tokens and value in string_tokens:row[col]=string_tokens[value]
                    if table=='Data_Car':
                        row['Thumbnail']=row['Thumbnail'].replace('Thumbnail_'+str(delta['carId']), 'Thumbnail_'+str(maps['Data_Car'][str(delta['carId'])])) if 'Thumbnail' in row else row.get('Thumbnail')
                        if 'Thumbnail' not in original:row.pop('Thumbnail',None)
                        make=row.get('MakeID')
                        if make is not None:
                            existing=[r for r in rows(src,'List_CarMake') if r['ID']==make]
                            if existing and 'MakeName' in row:row['MakeName']=existing[0]['DisplayName']
                    columns=list(row);dst.execute('INSERT INTO '+qi(table)+' ('+','.join(map(qi,columns))+') VALUES ('+','.join('?' for _ in columns)+')',[row[c] for c in columns]);inserted.setdefault(table,[]).append(row)
            for table,original in before.items():
                if original-counter(dst,table):raise ValueError('Unrelated recipient rows changed: '+table)
            if Counter(dst.execute('PRAGMA foreign_key_check'))-fk_before:raise ValueError('New foreign key violations')
            for table,items in inserted.items():
                for row in items:
                    for col,(target,pk) in links(dst,table).items():
                        if row[col] not in (None,0,-1) and dst.execute('SELECT count(*) FROM '+qi(target)+' WHERE '+qi(pk)+'=?',(row[col],)).fetchone()[0]!=1:raise ValueError('Unresolved rebased relationship: '+table+'.'+col)
            if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Rebased database integrity failed')
        return dict(maps=maps,inserted=inserted,carId=maps['Data_Car'][str(delta['carId'])],nativeMaps=native_maps)

def merge_strings(delta,mount,files):
    tokens={};added={}
    for relative,members in delta['strings'].items():
        source=effective(mount,relative);target=Path(files)/relative;target.parent.mkdir(parents=True,exist_ok=True)
        changes={}
        with zipfile.ZipFile(source) as z:
            for member,items in members.items():
                data=z.read(member);state=read(data);present={name:(k,state['values'][k]) for k,name in state['names'].items()}
                new={}
                for name,value in items.items():
                    original=hash16(name);chosen=name;attempt=0
                    while hash16(chosen)==65535 or hash16(chosen) in state['values'] or hash16(chosen) in [hash16(n) for n in new]:
                        if chosen in present and present[chosen][1]==value:break
                        attempt+=1;chosen=name+'_'+str(attempt)
                    if chosen not in present:new[chosen]=value
                    token=lambda k:'_&'+str(hash16(Path(member).stem)<<16|k)
                    old,newtoken=token(original),token(hash16(chosen))
                    if old in tokens and tokens[old]!=newtoken:raise ValueError('Locale token allocation disagrees between languages')
                    tokens[old]=newtoken
                if new:changes[member]=add(data,new)[0];added.setdefault(relative,{})[member]=new
        rewrite_locale(source,target,changes)
    return tokens,added

def rewrite_locale(source,target,changes):
    with zipfile.ZipFile(source) as z,zipfile.ZipFile(target,'w') as out:
        for member in z.infolist():
            item=copy.copy(member);extra=bytearray(item.extra);at=0;offset=out.fp.tell()+30+len(item.filename.encode('utf-8'))+len(extra)
            while at+4<=len(extra):
                tag,size=struct.unpack_from('<HH',extra,at)
                if tag==0x1123:
                    if size<4:raise ValueError('Invalid native locale offset')
                    struct.pack_into('<I',extra,at+4,offset)
                at+=4+size
            item.extra=bytes(extra);out.writestr(item,changes.get(item.filename,z.read(item.filename)))
