"""Discover source labels and catalogue images without donor identity or private recipes."""
from pathlib import Path
import re
import zipfile
from manufacturer_adapter import text
from thumbnail_adapter import bucket


def model_label(label, manufacturer, year):
    """FH2 renders make/year separately; remove only exact metadata prefixes."""
    value=re.sub(r'\s+', ' ', label).strip()
    make=re.sub(r'\s+', ' ', manufacturer).strip()
    # Both source full-name orders occur. Never replace internal model words.
    for _ in range(2):
        previous=value
        value=re.sub(r'^'+re.escape(str(year))+r'\s+', '', value, count=1)
        if make:value=re.sub(r'^'+re.escape(make)+r'\s+', '', value, count=1, flags=re.IGNORECASE)
        if not value:raise ValueError('Source model label empty after metadata separation')
        if value==previous:break
    return value


def resolve(source, car, archive, materials=None, requested_name=None):
    archive = Path(archive)
    roots = [archive.parent.parent]
    if materials:
        path = Path(materials)
        if len(path.parents) > 2:
            roots.append(path.parents[2])
    roots = list(dict.fromkeys(roots))
    generated = car['MediaName'].replace('_', ' ')
    report = dict(status='SOURCE_PRESENTATION_PARTIAL', name=requested_name or generated,
                  nameOrigin='EXPLICIT' if requested_name and requested_name != generated else 'ARCHIVE_FALLBACK',
                  thumbnails={}, limitations=[])
    locale = next((root / 'stripped/stringtables/EN.zip' for root in roots
                   if (root / 'stripped/stringtables/EN.zip').is_file()), None)
    if locale:report['locale']=str(locale)
    if report['nameOrigin'] != 'EXPLICIT':
        if locale:
            model = text(locale, 'Data_Car', car['DisplayName']).strip()
            make_row = source.execute('SELECT DisplayName FROM List_CarMake WHERE ID=?', (car['MakeID'],)).fetchone()
            if not make_row:
                raise ValueError('Source manufacturer identity missing')
            make = text(locale, 'List_CarMake', make_row[0]).strip()
            if not model or not make:
                raise ValueError('Empty source vehicle label')
            report.update(name=model_label(model,make,car['Year']),
                          sourceFullLabel=model,sourceManufacturer=make,sourceYear=car['Year'],
                          nameOrigin='SOURCE_LOCALIZATION', locale=str(locale))
        else:
            report['limitations'].append('Source English localization unavailable; archive-derived label used.')
    reference = car.get('Thumbnail')
    if reference:
        base = bucket(reference)
        for target, suffix in [('RC0', ''), ('RC0HiRes', 'HiRes')]:
            for root in roots:
                candidate = root / 'stripped' / (base + suffix + '.zip')
                if not candidate.is_file():
                    continue
                with zipfile.ZipFile(candidate) as images:
                    matches = [n for n in images.namelist() if n.replace('\\', '/').rsplit('/', 1)[-1].lower() == f"thumbnail_{car['Id']}_big.swatchbin"]
                if len(matches) > 1:
                    raise ValueError('Ambiguous source vehicle thumbnail')
                if matches:
                    report['thumbnails'][target] = str(candidate)
                    break
    if 'RC0' not in report['thumbnails']:
        report['limitations'].append('Source catalogue image unavailable; native donor image retained.')
    if report['nameOrigin'] == 'SOURCE_LOCALIZATION' and 'RC0' in report['thumbnails']:
        report['status'] = 'SOURCE_PRESENTATION_RESOLVED_RUNTIME_UNPROVEN'
    return report
