"""Register missing source manufacturers and convert source logos in staging."""
import copy
import json
from pathlib import Path
import sqlite3
import struct
import zipfile
from string_table_codec import add, hash16, read
from vehicle_category import compact_strings
from process_runner import run_process


def text(locale, table, token):
    with zipfile.ZipFile(locale) as archive:
        raw = archive.read(table + '.str')
    if raw.startswith(b'LSB2'):
        return read(raw)['values'][int(token[2:]) & 65535]
    title, values, _ = compact_strings(raw)
    if title != table:
        raise ValueError('Localization namespace mismatch')
    return values[int(token[2:]) & 0xffffffff]


def append_label(archive, label, value):
    temp = archive.with_suffix('.manufacturer.tmp')
    found = 0
    with zipfile.ZipFile(archive) as source, zipfile.ZipFile(temp, 'x') as target:
        for member in source.infolist():
            info = copy.copy(member); data = source.read(member.filename)
            if member.filename == 'List_CarMake.str':
                found += 1
                data, _ = add(data, {label: value})
            extra = bytearray(info.extra); at = 0
            offset = target.fp.tell() + 30 + len(info.filename.encode('utf-8')) + len(extra)
            while at + 4 <= len(extra):
                tag, size = struct.unpack_from('<HH', extra, at)
                if tag == 0x1123:
                    struct.pack_into('<I', extra, at + 4, offset)
                at += 4 + size
            info.extra = bytes(extra); target.writestr(info, data)
    if found != 1:
        temp.unlink()
        raise ValueError('Unique native manufacturer string table required')
    temp.replace(archive)
    return '_&' + str(hash16('List_CarMake') << 16 | hash16(label))


def stage(source, target, source_car, target_car, media, package_files, mount,
          source_media, tool, runtime, output, source_locale=None):
    source.row_factory = target.row_factory = sqlite3.Row
    make = dict(source.execute('SELECT * FROM List_CarMake WHERE ID=?', (source_car['MakeID'],)).fetchone())
    existing = target.execute('SELECT * FROM List_CarMake WHERE lower(ManufacturerCode)=lower(?)',
                              (make['ManufacturerCode'],)).fetchall()
    if len(existing) > 1:
        raise ValueError('Ambiguous native manufacturer code')
    country_report=None
    if existing:
        native = dict(existing[0]); created = False
    else:
        source_media, mount, package_files, output = map(Path, (source_media, mount, package_files, output))
        output.mkdir(parents=True, exist_ok=False)
        locale = Path(source_locale) if source_locale else source_media / 'stripped/stringtables/EN.zip'
        if source_locale:source_media=locale.parent.parent.parent
        name = text(locale, 'List_CarMake', make['DisplayName'])
        country = source.execute('SELECT Country FROM List_Country WHERE CountryID=?', (make['CountryID'],)).fetchone()
        country_name = text(locale, 'List_Country', country[0])
        native_locale = mount / 'media/stripped/stringtables/EN.zip'
        countries = [r['CountryID'] for r in target.execute('SELECT * FROM List_Country')
                     if text(native_locale, 'List_Country', r['Country']).casefold() == country_name.casefold()]
        if len(countries)>1:
            raise ValueError('Source manufacturer country has ambiguous semantic matches')
        native = dict(target.execute('SELECT m.* FROM List_CarMake m JOIN Data_Car c ON c.MakeID=m.ID WHERE c.Id=?',
                                     (target_car,)).fetchone())
        template = dict(native)
        country_report=dict(sourceCountry=country_name,sourceCountryID=make['CountryID'],status='SEMANTIC_MATCH' if countries else 'NATIVE_COUNTRY_FALLBACK',sourceAccurate=bool(countries))
        if not countries:
            countries=[native['CountryID']]
            country_report['limitation']='Source country absent from FH2; native foundation country retained, not source-accurate'
        country_report['targetCountryID']=countries[0]
        native.update(ID=target.execute('SELECT coalesce(max(ID),0)+1 FROM List_CarMake').fetchone()[0],
                      ManufacturerCode=make['ManufacturerCode'], CountryID=countries[0],
                      IconPathBase=make['ManufacturerCode'])
        for field in ('IconPath', 'IconPathLarge'):
            def resource(ref):
                parts = ref.replace('\\', '/').split('/')
                if len(parts) < 2 or not parts[-1] or '..' in parts:
                    raise ValueError('Invalid manufacturer resource reference')
                return parts[-2], parts[-1]
            sb, se = resource(make[field]); nb, ne = resource(template[field])
            folder = output / field
            run_process(['dotnet', str(tool), '--texture-resize',
                         str(mount / 'media/stripped' / (nb + '.zip')),
                         str(source_media / 'stripped' / (sb + '.zip')), str(folder),
                         str(runtime), ne, se], check=True, capture_output=True)
            report = json.loads((folder / 'validation.json').read_text(encoding='utf-8'))
            if not report['rows'] or not all(r['roundtripExact'] for r in report['rows']):
                raise ValueError('Manufacturer logo texture roundtrip failed')
            destination = package_files / 'mediapc/cars' / media.lower() / 'UI/manufacturer' / (field + '.swatchbin')
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((folder / 'converted.swatchbin').read_bytes())
            native[field] = 'game:\\media\\cars\\' + media.lower() + '\\UI\\manufacturer\\' + destination.name
        label = 'IDS_PortMake_' + str(native['ID'])
        tokens = [append_label(package_files / 'mediapc/stripped/stringtables' / (lang + '.zip'), label, name)
                  for lang in ('EN', 'GB')]
        if len(set(tokens)) != 1:
            raise ValueError('Manufacturer localization identity differs')
        native['DisplayName'] = native['Profile'] = tokens[0]
        keys = list(native)
        target.execute('INSERT INTO List_CarMake (' + ','.join('"' + k + '"' for k in keys)
                       + ') VALUES (' + ','.join('?' for _ in keys) + ')', [native[k] for k in keys])
        created = True
    target.execute('UPDATE Data_Car SET MakeID=?,MakeName=?,MakeIcon=? WHERE Id=?',
                   (native['ID'], native['DisplayName'], source_car.get('MakeIcon', native['IconPathBase']), target_car))
    return dict(status='SOURCE_MANUFACTURER_REGISTERED_RUNTIME_UNPROVEN', sourceCode=make['ManufacturerCode'],
                targetMake=native['ID'], country=country_report, created=created, sourceLogoConverted=created,
                limitations=['New logos use native texture dimensions; UI rendering requires gameplay verification',
                             'Manufacturer profile uses the source display label, not full source descriptive text'])
