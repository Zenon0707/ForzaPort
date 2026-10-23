"""Source-driven experimental suspension/steering contracts; no live game access."""
import json
import math
from pathlib import Path
import sqlite3
import struct
from stock_adapter import columns, one

NAME = 'ForzaPortSteering.bin'
MAGIC = b'FPSTEER1'


def add_drift(source, target, sid, tid):
    """Use semantic source profile names, never a vehicle ID or source profile number.

    FH2 has no drift menu type: the extra choice deliberately uses its Race
    suspension presentation. Calibration is handled by the normal upgrade pass.
    """
    source.row_factory = target.row_factory = sqlite3.Row
    if not columns(source, 'List_SteeringSettings'):
        return {}, []
    drift = {r['SteeringSettingsID'] for r in source.execute('select * from List_SteeringSettings')
             if r['Name'].casefold() == 'drift'}
    candidates = [dict(r) for r in source.execute('select * from List_UpgradeSpringDamper where Ordinal=? and IsStock=0', (sid,))
                  if r['SteeringSettingsProfileID'] in drift]
    targets = [dict(r) for r in target.execute('select * from List_UpgradeSpringDamper where Ordinal=?', (tid,))]
    mapping, notes = {}, []
    if len(candidates) > 1:
        raise ValueError('Ambiguous source drift suspension')
    for src in candidates:
        matching = [r for r in targets if not r['IsStock'] and r['Level'] == src['Level']]
        if len(matching) == 1:
            mapping[matching[0]['Id']] = src['Id']
            continue
        if matching:
            raise ValueError('Ambiguous target drift suspension')
        templates = [r for r in targets if not r['IsStock'] and r['Level'] == 3]
        if len(templates) != 1 or target.execute('select count(*) from Upgrades where cast(TypeId as int)=13 and Level=3').fetchone()[0] != 1:
            notes.append(dict(sourcePart=src['Id'], status='UNSUPPORTED', reason='Unique native Race suspension/template unavailable'))
            continue
        row = templates[0].copy()
        row.update(Id=target.execute('select coalesce(max(Id),0)+1 from List_UpgradeSpringDamper').fetchone()[0], Price=src['Price'])
        target.execute('insert into List_UpgradeSpringDamper('+','.join('"'+k+'"' for k in row)+') values('+','.join('?' for _ in row)+')', list(row.values()))
        mapping[row['Id']] = src['Id']
        notes.append(dict(sourcePart=src['Id'], targetPart=row['Id'], status='EXPERIMENTAL_DRIFT_CHOICE',
                          price=src['Price'],
                          menu='Additional Race suspension; source drift price and compatible physics',
                          limits='Native Race label/icon retained. Source steering response rates are not emulated.'))
    return mapping, notes


def contract(source, target, sid, tid, calibration, extra):
    source.row_factory = target.row_factory = sqlite3.Row
    if not {'SteerMaxAngle','SteerMaxAngleFiltered'}<=set(columns(source,'List_UpgradeSpringDamper')):
        raise ValueError('Source suspension schema has no supported steering-limit fields')
    src = {r['Id']: dict(r) for r in source.execute('select * from List_UpgradeSpringDamper where Ordinal=?', (sid,))}
    stock = [r for r in src.values() if r['IsStock']]
    if len(stock) != 1:
        raise ValueError('Unique source stock suspension required')
    mapped = {r['targetPart']: r['sourcePart'] for r in calibration['parts'] if r['table'] == 'List_UpgradeSpringDamper'}
    entries, rear = [], []
    for row in target.execute('select * from List_UpgradeSpringDamper where Ordinal=? order by Id', (tid,)):
        chosen = src.get(mapped.get(row['Id']), stock[0])
        maximum, filtered = float(chosen['SteerMaxAngle']), float(chosen['SteerMaxAngleFiltered'])
        if filtered <= 0:
            filtered = maximum
        if not all(math.isfinite(v) and 0 < v <= 90 for v in (maximum, filtered)):
            raise ValueError('Unsupported source steering limit')
        entries.append(dict(carId=tid, partId=row['Id'], maximumDegrees=maximum, filteredDegrees=filtered,
                            sourcePartId=chosen['Id'], sourceChoiceMapped=row['Id'] in mapped,
                            fallback=None if row['Id'] in mapped else 'Source stock limits for unmatched native choice'))
    if columns(source, 'List_RearSteeringSettings'):
        for row in src.values():
            ident = row.get('RearSteeringSettingsID')
            if ident:
                profile = one(source, 'select * from List_RearSteeringSettings where Id=?', (ident,))
                rear.append(dict(sourcePartId=row['Id'], isStock=bool(row['IsStock']), profile=profile))
    return dict(version=1, status='EXPERIMENTAL_STEERING_RUNTIME_UNPROVEN', entries=entries, choices=extra,
                rearSteering=dict(sourceProfiles=rear, physicalSteeringConverted=False, rearWheelAnimationConverted=False,
                                  reason='No verified native rear-wheel force/orientation hook; source data preserved only'),
                runtimeVerified=False, sourceResponseRatesConverted=False)


def encode(report):
    entries = report['entries']
    if not entries or len(entries) > 64 or len({(r['carId'], r['partId']) for r in entries}) != len(entries):
        raise ValueError('Invalid experimental steering selection set')
    data = bytearray(MAGIC + struct.pack('<I', len(entries)))
    for r in entries:
        if not all(isinstance(r[k], int) and 0 < r[k] < 2**31 for k in ('carId','partId')) or not all(math.isfinite(r[k]) and 0 < r[k] <= 90 for k in ('maximumDegrees','filteredDegrees')):
            raise ValueError('Invalid experimental steering record')
        data += struct.pack('<iiff', r['carId'], r['partId'], r['maximumDegrees'], r['filteredDegrees'])
    return bytes(data)


def publish(own, report):
    own = Path(own)
    (own/NAME).write_bytes(encode(report))
    (own/'ForzaPortSteering.json').write_text(json.dumps(report, indent=2, allow_nan=False))


def sidecar(files, media, report):
    path=Path(files)/'mediapc/cars'/(media.lower()+'.fpsteering')
    path.write_bytes(encode(report))
    return path


def validate(own, report, car_id, parts, runtime_file=None):
    own=Path(own)
    if not report:
        if (own/NAME).exists() or (own/'ForzaPortSteering.json').exists() or (runtime_file is not None and Path(runtime_file).exists()):
            raise ValueError('Undeclared experimental steering payload')
        return
    if report.get('version')!=1 or any(r['carId']!=car_id for r in report['entries']):
        raise ValueError('Experimental steering owner mismatch')
    if {r['partId'] for r in report['entries']}!=set(parts):
        raise ValueError('Incomplete experimental suspension coverage')
    if (own/NAME).read_bytes()!=encode(report) or json.loads((own/'ForzaPortSteering.json').read_text())!=report:
        raise ValueError('Experimental steering payload/report differs')
    if runtime_file is not None and Path(runtime_file).read_bytes()!=encode(report):
        raise ValueError('Experimental runtime sidecar differs')


def rebind(own, report, result):
    """Recipient IDs are authoritative; never leave a runtime map using staging IDs."""
    import copy
    report = copy.deepcopy(report)
    ids = result['maps'].get('List_UpgradeSpringDamper', {})
    for row in report['entries']:
        if str(row['partId']) not in ids:
            raise ValueError('Missing recipient experimental suspension mapping')
        row.update(carId=result['carId'], partId=ids[str(row['partId'])])
    for row in report['choices']:
        if 'targetPart' in row:
            row['targetPart'] = ids[str(row['targetPart'])]
    publish(own, report)
    return report
