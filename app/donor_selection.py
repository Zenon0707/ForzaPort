"""Deterministic native donor planning from data and archive capabilities."""
from collections import Counter
from pathlib import Path
import math
import sqlite3
import zipfile


def archive_capabilities(path):
    with zipfile.ZipFile(path) as archive:
        names = [n.replace('\\', '/').lower() for n in archive.namelist()]
    return dict(scene=any(n.endswith('.carbin') for n in names),
                skeleton=any(n.endswith('_skeleton.modelbin') for n in names),
                animationBind=any(n.endswith('_skeleton.gr2') for n in names),
                stockWheels=any(n.endswith(('wheellf.modelbin', 'wheel_lf.modelbin',
                                           'wheellr.modelbin', 'wheel_lr.modelbin')) for n in names),
                steering=any('steeringwheel' in n and n.endswith('.modelbin') for n in names))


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


def choose(source, native, car, archives, source_zip, override=None):
    source.row_factory = native.row_factory = sqlite3.Row
    src = dict(car) | body(source, car['Id'])
    electric = source.execute('SELECT EngineConfig FROM List_EngineConfig WHERE ConfigID=?',
                              (car['EngineConfigID'],)).fetchone()[0] == 'E'
    engine = None if electric else stock_engine(source, car['Id'])
    requirements = archive_capabilities(source_zip)
    accepted, rejected = [], []
    for raw in native.execute('SELECT * FROM Data_Car ORDER BY Id').fetchall():
        row = dict(raw)
        if override is not None and row['Id'] != override:
            continue
        try:
            config = native.execute('SELECT EngineConfig FROM List_EngineConfig WHERE ConfigID=?',
                                    (row['EngineConfigID'],)).fetchone()[0]
            if (config == 'E') != electric:
                raise ValueError('Electric/combustion foundation mismatch')
            candidate_engine = None if electric else stock_engine(native, row['Id'])
            if not electric and any(candidate_engine[k] != engine[k] for k in
                                    ('ConfigID', 'CylinderID', 'AspirationID_Stock', 'VariableTimingID')):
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
            accepted.append(dict(id=row['Id'], media=row['MediaName'], score=value,
                                 scoreTerms=terms, capabilities=caps))
        except (ValueError, OSError, zipfile.BadZipFile) as exc:
            rejected.append(dict(id=row['Id'], reason=str(exc)))
    if not accepted:
        raise ValueError('No structurally compatible native donor; override cannot bypass requirements. '+ '; '.join(str(n)+' '+reason for reason,n in Counter(r['reason'] for r in rejected).most_common(4)))
    accepted.sort(key=lambda r: (r['score'], r['id']))
    best = accepted[0]
    return best | dict(electric=electric, reason='Structural requirements plus deterministic layout/dimension/physics score',
                       requirements=requirements, candidates=accepted[:10], rejected=rejected,
                       limitations=['Archive capability presence does not prove rig/controller equivalence',
                                    'Used-bone transforms and converted geometry are validated by conversion passes',
                                    'Driver pose remains donor-derived until a dedicated alignment pass succeeds'])
