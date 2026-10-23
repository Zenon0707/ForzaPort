"""Deterministic native donor planning from data and archive capabilities."""
from collections import Counter
from pathlib import Path
import math
import sqlite3
import zipfile
import xml.etree.ElementTree as ET


def archive_capabilities(path):
    with zipfile.ZipFile(path) as archive:
        names = [n.replace('\\', '/').lower() for n in archive.namelist()]
        by_name={n.replace('\\','/').lower():n for n in archive.namelist()}
        clips={Path(n).stem:n for n in names if n.startswith('animations/') and n.endswith('.gr2')}
        declared=set()
        for name in names:
            if not name.endswith('/mojoconfig.xml'):continue
            raw=archive.read(by_name[name])
            if len(raw)>1024*1024:raise ValueError('Animation controller config exceeds bound')
            try:config=ET.fromstring(raw)
            except ET.ParseError as error:raise ValueError('Malformed animation controller config') from error
            for element in config.iter():
                if element.tag in ('AutovistaEvent','GaugeNormaliser') and element.get('Name'):
                    declared.add(element.get('Name').casefold())
        projector_sides=[]
        if 'lightpresets.bin' in by_name:
            from lighting_adapter import parse,side
            projector_sides=sorted({s for row in parse(archive.read(by_name['lightpresets.bin'])) if (s:=side(row))})
    return dict(scene=any(n.endswith('.carbin') for n in names),
                skeleton=any(n.endswith('_skeleton.modelbin') for n in names),
                animationBind=any(n.endswith('_skeleton.gr2') for n in names),
                stockWheels=any(n.endswith(('wheellf.modelbin', 'wheel_lf.modelbin',
                                           'wheellr.modelbin', 'wheel_lr.modelbin')) for n in names),
                steering=any('steeringwheel' in n and n.endswith('.modelbin') for n in names),
                clips=clips,declaredControllers=sorted(declared),projectorSides=projector_sides)


def controller_compatibility(source,native):
    mapped={};missing=[]
    for name in source.get('declaredControllers',[]):
        clips=native.get('clips',{})
        keys=[name] if name in clips else [name+'_open',name+'_close']
        if all(k in clips for k in keys):mapped[name]=[clips[k] for k in keys]
        else:missing.append(name)
    sides=sorted(set(source.get('projectorSides',[]))-set(native.get('projectorSides',[])))
    return dict(mappedControllers=mapped,unmappedControllers=missing,missingProjectorSides=sides,
                status='DECLARATION_MATCH_ONLY_NOT_RETARGETED',
                limits='Clip names and projector sides guide donor selection; pivots, skeleton curves and visible lamp channels still need independent conversion/validation.')


def score(source, candidate):
    terms = {}
    for field, weight in [('DriveTypeID', 8), ('EnginePlacementID', 5),
                          ('IsOpenWheel', 8), ('IsOpenCockpit', 3)]:
        if source.get(field) is not None and candidate.get(field) is not None:
            terms[field] = weight * (source[field] != candidate[field])
    for field, weight in [('CurbWeight', 2), ('Wheelbase', 8), ('Width', 3),
                          ('Length', 2), ('Height', 2), ('FrontWheelDiameterIN', 1),
                          ('RearWheelDiameterIN', 1)]:
        a, b = source.get(field), candidate.get(field)
        if a is not None and b is not None:
            if not math.isfinite(float(a)) or not math.isfinite(float(b)) or a <= 0 or b <= 0:
                raise ValueError('Invalid donor metric: ' + field)
            terms[field] = weight * abs(math.log(b / a))
    return round(sum(terms.values()), 8), terms


def stock_engine(db, car):
    rows = db.execute('SELECT e.* FROM Data_Engine e JOIN List_UpgradeEngine u '
                      'ON u.EngineID=e.EngineID WHERE u.Ordinal=? AND u.IsStock=1', (car,)).fetchall()
    if len(rows) != 1:
        raise ValueError('Unique stock engine required')
    return dict(rows[0])


def body(db, car):
    rows = db.execute('SELECT b.Wheelbase,b.Width,b.Length,b.Height FROM Data_CarBody b '
                      'JOIN List_UpgradeCarBody u ON u.CarBodyID=b.Id '
                      'WHERE u.Ordinal=? AND u.IsStock=1', (car,)).fetchall()
    if len(rows) != 1:
        raise ValueError('Unique stock body required')
    return dict(rows[0])


def layout_identity(db,car):
    result={}
    for field,table,column in [('EnginePlacementID','List_EnginePlacement','EnginePlacement'),('DriveTypeID','List_DriveType','DriveType')]:
        rows=db.execute('SELECT "'+column+'" FROM "'+table+'" WHERE ID=?',(car[field],)).fetchall()
        if len(rows)!=1 or not isinstance(rows[0][0],str) or not rows[0][0].strip():raise ValueError('Missing semantic native layout: '+field)
        result[field]=rows[0][0].strip().casefold()
    return result


def choose(source, native, car, archives, source_zip, override=None):
    source.row_factory = native.row_factory = sqlite3.Row
    src = dict(car) | body(source, car['Id'])
    electric = source.execute('SELECT EngineConfig FROM List_EngineConfig WHERE ConfigID=?',
                              (car['EngineConfigID'],)).fetchone()[0] == 'E'
    engine = None if electric else stock_engine(source, car['Id'])
    source_layout=layout_identity(source,car)
    requirements = archive_capabilities(source_zip)
    accepted, rejected = [], []
    for raw in native.execute('SELECT * FROM Data_Car ORDER BY Id').fetchall():
        row = dict(raw)
        if override is not None and row['Id'] != override:
            continue
        try:
            candidate_layout=layout_identity(native,row)
            if candidate_layout!=source_layout:raise ValueError('Engine placement/driven axle semantic foundation mismatch')
            config = native.execute('SELECT EngineConfig FROM List_EngineConfig WHERE ConfigID=?',
                                    (row['EngineConfigID'],)).fetchone()[0]
            if (config == 'E') != electric:
                raise ValueError('Electric/combustion foundation mismatch')
            candidate_engine = None if electric else stock_engine(native, row['Id'])
            if not electric and any(candidate_engine[k] != engine[k] for k in
                                    ('ConfigID', 'AspirationID_Stock', 'VariableTimingID')):
                raise ValueError('Stock engine adapter layout/cylinder/aspiration/timing incompatible')
            path = Path(archives) / (row['MediaName'] + '.zip')
            if not path.is_file():
                raise ValueError('Native archive absent')
            caps = archive_capabilities(path)
            if not all(caps[k] for k in ('scene', 'skeleton', 'stockWheels')):
                raise ValueError('Native scene/skeleton/stock-wheel foundation incomplete')
            if requirements['steering'] and not caps['animationBind']:
                raise ValueError('Native animation bind required for source steering')
            value, terms = score(src, row | body(native, row['Id']))
            engine_approximation = None
            if not electric and candidate_engine['CylinderID'] != engine['CylinderID']:
                from engine_compatibility import cylinder_approximation
                engine_approximation = cylinder_approximation(source,native,engine,candidate_engine)
                terms['CylinderApproximation'] = 100 + abs(engine_approximation['sourceCylinders']-engine_approximation['nativeCylinders'])
            compatibility=controller_compatibility(requirements,caps)
            terms['MissingDeclaredControllers']=3*len(compatibility['unmappedControllers'])
            terms['MissingProjectorSides']=8*len(compatibility['missingProjectorSides'])
            value=round(sum(terms.values()),8)
            accepted.append(dict(id=row['Id'], media=row['MediaName'], score=value,
                                 scoreTerms=terms, capabilities=caps,controllerCompatibility=compatibility,engineApproximation=engine_approximation))
        except (ValueError, OSError, zipfile.BadZipFile) as exc:
            rejected.append(dict(id=row['Id'], reason=str(exc)))
    if not accepted:
        raise ValueError('No structurally compatible native donor; override cannot bypass requirements. '+ '; '.join(str(n)+' '+reason for reason,n in Counter(r['reason'] for r in rejected).most_common(4)))
    accepted.sort(key=lambda r: (r['engineApproximation'] is not None, abs(r['engineApproximation']['sourceCylinders']-r['engineApproximation']['nativeCylinders']) if r['engineApproximation'] else 0, r['score'], r['id']))
    best = accepted[0]
    return best | dict(electric=electric, reason='Structural requirements plus deterministic layout/dimension/physics score',
                       requirements=requirements, candidates=accepted[:10], rejected=rejected,
                       limitations=['Archive capability presence does not prove rig/controller equivalence',
                                    'Used-bone transforms and converted geometry are validated by conversion passes',
                                    'Driver pose remains donor-derived until a dedicated alignment pass succeeds'])
