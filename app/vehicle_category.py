"""Translate category memberships by validated localized hierarchy, never numeric IDs."""
import json,re,sqlite3,struct,zipfile
from pathlib import Path
from string_table_codec import read,hash16


def compact_strings(data):
    """Read the observed FH6 two-section UTF-8 table; reject other layouts."""
    if len(data)<140 or data[:2]!=b"\x00\x08" or struct.unpack_from("<H",data,130)[0]!=2:
        raise NotImplementedError("Unsupported source localization layout")
    title=data[2:130].split(b"\0",1)[0].decode("ascii")
    offsets=struct.unpack_from("<2I",data,132);expected=140;sections=[]
    for start in offsets:
        if start!=expected or start>len(data)-12:raise ValueError("Invalid string section bounds")
        size,poolsize,count=struct.unpack_from("<3I",data,start)
        if count>10000 or size!=count*8+poolsize or start+12+size>len(data):raise ValueError("Invalid string section size")
        poolstart=start+12+count*8;pool=data[poolstart:poolstart+poolsize];values={}
        for i in range(count):
            key,offset=struct.unpack_from("<2I",data,start+12+i*8)
            if key in values or offset>=len(pool) or (offset and pool[offset-1]!=0):raise ValueError("Ambiguous string entry")
            end=pool.find(b"\0",offset)
            if end<0:raise ValueError("Unterminated string")
            values[key]=pool[offset:end].decode("utf-8")
        sections.append(values);expected=start+12+size
    if expected!=len(data) or set(sections[0])!=set(sections[1]):raise ValueError("Mismatched string sections")
    if len(set(sections[1].values()))!=len(sections[1]):raise ValueError("Duplicate string identity")
    return title,sections[0],sections[1]


def catalog(db,locale):
    with zipfile.ZipFile(locale) as archive:
        matches=[n for n in archive.namelist() if n.lower()=="carbuckets.str"]
        if len(matches)!=1:raise ValueError("Missing/ambiguous CarBuckets string table")
        raw=archive.read(matches[0])
    if raw.startswith(b"LSB2"):
        decoded=read(raw);values=decoded['values'];names=decoded['names'];kind="FH2_LSB2"
    else:
        title,values,names=compact_strings(raw)
        if title!="CarBuckets":raise ValueError("Source localization namespace differs")
        kind="FH6_COMPACT_UTF8"
    rows=db.execute('SELECT Id,Name,ParentBucketId FROM CarBuckets').fetchall();result={};namespace=set()
    lookup={name:key for key,name in names.items()}
    for bid,token,parent in rows:
        name="IDS_Name_"+str(bid)
        if name not in lookup or not re.fullmatch(r"_&[0-9]+",str(token)):raise ValueError("Unresolved bucket localization identity")
        key=lookup[name];number=int(token[2:])
        if kind=="FH2_LSB2":
            if number!=(hash16('CarBuckets')<<16|key):raise ValueError("Native bucket token differs from string identity")
        else:
            if number&0xffffffff!=key:raise ValueError("Source bucket token differs from string identity")
            namespace.add(number>>32)
        result[bid]=dict(id=bid,name=values[key],parent=parent,token=token)
    if kind=="FH6_COMPACT_UTF8" and len(namespace)!=1:raise ValueError("Ambiguous source bucket namespace")
    for bid,row in result.items():
        seen={bid};parent=row['parent'];ancestors=[]
        while parent:
            if parent not in result or parent in seen:raise ValueError("Broken bucket hierarchy")
            seen.add(parent);ancestors.append(result[parent]['name']);parent=result[parent]['parent']
        row['ancestors']=ancestors
    return result


def memberships(db,cid):
    cursor=db.execute('SELECT CarBucket,BucketHero FROM Data_Car_Buckets WHERE CarId=? ORDER BY CarBucket,BucketHero',(cid,))
    return [dict(bucket=r[0],hero=r[1]) for r in cursor]


def compatible_identity(name,ancestors):
    identity=(name.strip().casefold(),tuple(v.strip().casefold() for v in ancestors))
    # Native era grouping is a documented approximation, never a numeric-ID copy.
    return ('90s rally',('iconic rally',)) if identity==('retro rally',('iconic rally',)) else identity


def adapt(source,target,sid,tid,source_locale,native_locale):
    if source.execute('SELECT count(*) FROM Data_Car WHERE Id=?',(sid,)).fetchone()[0]!=1 or target.execute('SELECT count(*) FROM Data_Car WHERE Id=?',(tid,)).fetchone()[0]!=1:
        raise ValueError("Category vehicle identity missing/ambiguous")
    before=memberships(target,tid);report=dict(sourceCar=sid,targetCar=tid,before=before,status="DONOR_RETAINED_UNSUPPORTED_CATEGORY",translated=[],sourceAccurate=False,runtimeVerified=False)
    if not source_locale or not Path(source_locale).is_file() or not Path(native_locale).is_file():
        report['reason']="Source/native English category locale unavailable; donor category explicitly retained";return report
    try:src=catalog(source,source_locale);dst=catalog(target,native_locale)
    except NotImplementedError as error:
        report['reason']=str(error)+"; donor category explicitly retained";return report
    original=memberships(source,sid);report['sourceMemberships']=original
    def identity(row):return (row['name'].strip().casefold(),tuple(v.strip().casefold() for v in row['ancestors']))
    mapping=[]
    for member in original:
        if member['bucket'] not in src:raise ValueError("Orphan source category membership")
        row=src[member['bucket']];matches=[r for r in dst.values() if identity(r)==identity(row)]
        if not matches:matches=[r for r in dst.values() if identity(r)==compatible_identity(row['name'],row['ancestors'])]
        if len(matches)>1:raise ValueError("Ambiguous semantic target category")
        if not matches:
            report['reason']="No exact localized hierarchy match for "+row['name']+"; donor category explicitly retained";return report
        match=matches[0];mapping.append(dict(sourceBucket=row['id'],sourceName=row['name'],sourceAncestors=row['ancestors'],targetBucket=match['id'],targetName=match['name'],targetAncestors=match['ancestors'],targetToken=match['token'],targetParent=match['parent']))
    if not mapping:
        report['reason']="Source has no category membership; donor category explicitly retained";return report
    if len({r['targetBucket'] for r in mapping})!=len(mapping):raise ValueError("Duplicate translated bucket membership")
    target.execute('DELETE FROM Data_Car_Buckets WHERE CarId=?',(tid,))
    target.executemany('INSERT INTO Data_Car_Buckets(CarId,CarBucket,BucketHero) VALUES(?,?,0)',[(tid,r['targetBucket']) for r in mapping])
    exact=all(r["sourceName"].casefold()==r["targetName"].casefold() and r["sourceAncestors"]==r["targetAncestors"] for r in mapping)
    report.update(status="SOURCE_CATEGORY_TRANSLATED_RUNTIME_UNPROVEN" if exact else "SOURCE_CATEGORY_NATIVE_COMPATIBILITY_APPROXIMATION",sourceAccurate=exact,translated=sorted(mapping,key=lambda r:r['targetBucket']),after=memberships(target,tid),policy="Exact localized hierarchy preferred; Retro Rally maps to native 90s Rally as an era-group approximation; native dependencies retained. Source hero roles are not portable; BucketHero=0.")
    return report


def audit(target,report,tid):
    if report.get('targetCar')!=tid:raise ValueError("Category report target differs")
    expected=report.get('after') if report.get('translated') else report.get('before')
    if report.get('translated'):
        translated=report.get('translated',[])
        projected=sorted([dict(bucket=r['targetBucket'],hero=0) for r in translated],key=lambda r:r['bucket'])
        if not translated or report.get('status') not in ('SOURCE_CATEGORY_TRANSLATED_RUNTIME_UNPROVEN','SOURCE_CATEGORY_NATIVE_COMPATIBILITY_APPROXIMATION') or projected!=expected:raise ValueError('Incomplete semantic category evidence')
        for row in translated:
            if compatible_identity(row['sourceName'],row['sourceAncestors'])!=(row['targetName'].casefold(),tuple(v.casefold() for v in row['targetAncestors'])) and (row['sourceName'].casefold(),tuple(v.casefold() for v in row['sourceAncestors']))!=(row['targetName'].casefold(),tuple(v.casefold() for v in row['targetAncestors'])):raise ValueError('Category labels/hierarchy differ')
            actual=target.execute('SELECT Name,ParentBucketId FROM CarBuckets WHERE Id=?',(row['targetBucket'],)).fetchall()
            if [tuple(r) for r in actual]!=[(row['targetToken'],row['targetParent'])]:raise ValueError('Native category identity dependency changed')
    if memberships(target,tid)!=expected:raise ValueError("Category contract differs; donor category leaked or membership changed")
    for row in expected or []:
        if target.execute('SELECT count(*) FROM CarBuckets WHERE Id=?',(row['bucket'],)).fetchone()[0]!=1:raise ValueError("Missing native category dependency")
