"""Check fresh-build source/donor claims independently of payload hash validity."""
import hashlib,zipfile
from pathlib import Path
from vehicle_category import audit as audit_category
from visual_upgrade_plan import TABLES


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def driver_report(own,native,locators,retarget=None):
    own=Path(own)
    with zipfile.ZipFile(native) as archive:
        names={n.lower():n for n in archive.namelist()}
        clips=[]
        for p in sorted(own.rglob('*.gr2')):
            rel=p.relative_to(own).as_posix()
            if '/drivers/' not in '/'+rel.lower():continue
            name=names.get(rel.lower());data=archive.read(name) if name else None
            clips.append(dict(path=rel,sha256=sha(p),donorExact=data is not None and p.read_bytes()==data))
    if retarget and retarget.get('status')=='SOURCE_HIPS_RETARGETED_RUNTIME_UNPROVEN':
        return dict(status=retarget['status'],aligned=False,sourceAccurate=False,runtimeVerified=False,rootRetargeted=True,clips=clips,retarget=retarget,reason='Source seat-root translation implemented; native pose retained, hands/runtime fit unverified')
    return dict(status='DONOR_RETAINED_UNALIGNED',aligned=False,sourceAccurate=False,runtimeVerified=False,
                clips=clips,sourceAnchors=locators.get('locators',[]),
                reason='Camera/steering anchors do not retarget Hips, driver side, reach or hand clips; no source driver-pose adapter exists yet')


def audit(meta,db,own):
    if meta.get('conversionContractVersion')!=1:return
    own=Path(own);cid=meta['newCarId'];audit_category(db,meta['categoryTranslation'],cid)
    driver=meta['driverPlacement']
    if driver.get('status')=='SOURCE_HIPS_RETARGETED_RUNTIME_UNPROVEN':
        from driver_alignment import audit as audit_driver
        audit_driver(driver['retarget'],own)
        if driver.get('aligned') or driver.get('sourceAccurate') or driver.get('runtimeVerified'):raise ValueError('Driver runtime/source-pose fidelity is unverified')
        if meta.get('conversionCoverage',{}).get('features',{}).get('driver',{}).get('status')!='PARTIAL':raise ValueError('Retargeted root must remain partial driver coverage')
    else:
        if driver.get('aligned') or driver.get('sourceAccurate') or driver.get('status')!='DONOR_RETAINED_UNALIGNED':
            raise ValueError('Driver alignment claimed without an implemented source-pose adapter')
        if meta.get('conversionCoverage',{}).get('features',{}).get('driver',{}).get('status')!='UNIMPLEMENTED':
            raise ValueError('Unaligned driver must remain UNIMPLEMENTED in coverage')
    actual_clips={p.relative_to(own).as_posix() for p in own.rglob('*.gr2') if '/drivers/' in '/'+p.relative_to(own).as_posix().lower()}
    if actual_clips!={r['path'] for r in driver['clips']}:raise ValueError('Driver clip inventory differs from alignment evidence')
    for clip in driver['clips']:
        path=Path(clip['path'])
        if path.is_absolute() or '..' in path.parts or not (own/path).resolve().is_relative_to(own.resolve()):raise ValueError('Unsafe driver evidence path')
        if sha(own/path)!=clip['sha256']:raise ValueError('Driver clip differs from alignment evidence')
    identity=db.execute('SELECT w.MediaName,w.IconPath,c.StockWheelID FROM Data_Car c JOIN List_Wheels w ON w.ID=c.StockWheelID WHERE c.Id=?',(cid,)).fetchall()
    if len(identity)!=1 or any(str(v).casefold()!=meta['newMedia'].casefold() for v in identity[0][:2]):raise ValueError('Stock wheel identity leaked from donor or is missing')
    if db.execute('SELECT count(*) FROM Data_Car WHERE StockWheelID=?',(identity[0][2],)).fetchone()[0]!=1:raise ValueError('Imported stock wheel identity is shared with another car')
    wheels=meta.get('stockWheels',{})
    if wheels.get('status')=='VERIFIED_SOURCE_WHEEL_REUSED_RUNTIME_UNPROVEN':
        evidence=wheels.get('files')
        if not evidence:raise ValueError('Verified source wheel file evidence absent')
        names={(n+ending).lower() for n in (meta['newMedia'],meta['donorMedia']) for ending in ('_wheelLF.modelbin','_wheel_LF.modelbin')}
        actual={p.relative_to(own).as_posix() for p in own.rglob('*.modelbin') if p.name.lower() in names}
        if {r['path'] for r in evidence}!=actual:raise ValueError('Source wheel alias evidence differs')
        for row in evidence:
            if sha(own/row['path'])!=wheels['sourceSHA256']:raise ValueError('Verified source wheel regressed to donor/changed geometry')
    if wheels.get('status')=='SOURCE_STOCK_WHEEL_CONVERTED_RUNTIME_UNPROVEN':
        from source_wheels import audit as audit_wheels
        audit_wheels(wheels,own)
    visuals=meta.get('sourceVisualUpgrades')
    if visuals:
        if visuals.get('bodyKitGraph'):
            from bodykit_adapter import audit as audit_bodykits
            audit_bodykits(db,visuals)
            return
        owner=db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1',(cid,)).fetchall()
        if len(owner)!=1:raise ValueError('Visual contract body owner ambiguous')
        expected={table:set() for table in TABLES}
        for binding in visuals['bindings']:
            table='List_UpgradeRearWing' if binding['type']=='RearWing' else 'List_UpgradeCarBodyFrontBumper' if binding['type']=='FrontBumper' else None
            if table is None:raise ValueError('Unsupported visual proof type')
            expected[table].add(binding['targetPart'])
        for table,key in TABLES.items():
            identity=cid if key=='Ordinal' else owner[0][0]
            rows={r[0] for r in db.execute('SELECT Id FROM "'+table+'" WHERE "'+key+'"=? AND IsStock=0',(identity,))}
            if rows!=expected[table]:raise ValueError('Unproven donor-only visual choices leaked: '+table)
