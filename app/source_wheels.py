"""Convert source stock rim geometry; never read installed wheels or recipe caches."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import shutil
import zipfile
from process_runner import run_process

STATUS = 'SOURCE_STOCK_WHEEL_CONVERTED_RUNTIME_UNPROVEN'


def role(path):
    match = re.search(r'wheel_?(lf|rf|lr|rr)\.modelbin$', path.replace('\\', '/'), re.I)
    return match[1].upper() if match else None


def entries(names):
    result = {}
    for name in sorted(names):
        key = role(name)
        if key:
            if key in result:
                raise ValueError('Ambiguous stock wheel role: ' + key)
            result[key] = name
    return result


def select(available, requested):
    if requested in available:
        return available[requested]
    # Reuse the authored same-side model across axles only when that axle has
    # no independent geometry. Never collapse an explicitly authored rear axle.
    if not any(k[1] == requested[1] for k in available):
        same_side = [v for k, v in available.items() if k[0] == requested[0]]
        if len(same_side) == 1:
            return same_side[0]
    # A single canonical stock wheel is reused by the scene at every corner.
    # Multiple authored variants must not be silently collapsed or mirrored.
    if len(available) == 1:
        return next(iter(available.values()))
    raise ValueError('Missing source/native wheel role: ' + requested)


def stage(source, native, own, output, tool):
    source, native, own, output, tool = map(Path, (source, native, own, output, tool))
    if output.exists():
        raise FileExistsError(output)
    with zipfile.ZipFile(source) as archive:
        src = entries(archive.namelist())
    with zipfile.ZipFile(native) as archive:
        dst = entries(archive.namelist())
    if not src or not dst:
        raise ValueError('Source/native stock wheel geometry missing; donor substitution refused')
    aliases = [p for p in sorted(own.rglob('*.modelbin')) if role(p.name)]
    if not aliases:
        raise ValueError('Registered stock wheel aliases missing')
    output.mkdir(parents=True)
    conversions, files = {}, []
    # Convert every pair before changing any aliases in the staged car.
    for alias in aliases:
        key = role(alias.name)
        pair = (select(src, key), select(dst, key))
        if pair not in conversions:
            folder = output / ('wheel-' + str(len(conversions)))
            run_process(['dotnet', str(tool), '--convert-source-wheel', str(source), pair[0],
                         str(native), pair[1], str(folder)], check=True, capture_output=True)
            report = json.loads((folder / 'wheel-conversion.json').read_text(encoding='utf-8'))
            geometry = json.loads((folder / 'geometry.json').read_text(encoding='utf-8'))
            if (report['status'] != STATUS or not report['geometryVerified']
                    or report['sourceDraws'] != report['outputDraws']
                    or geometry['status'] != 'pass' or not geometry['checkedCorners']):
                raise ValueError('Source wheel completeness/geometry validation failed')
            conversions[pair] = (folder / 'wheel.modelbin', report, geometry)
        model, report, geometry = conversions[pair]
        files.append(dict(path=alias.relative_to(own).as_posix(), sourceEntry=pair[0],
                          sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
                          role=key, sourceDraws=report['sourceDraws'],
                          outputDraws=report['outputDraws'], checkedCorners=geometry['checkedCorners']))
    for alias, row in zip(aliases, files):
        pair = (row['sourceEntry'], select(dst, row['role']))
        shutil.copy2(conversions[pair][0], alias)
    result = dict(status=STATUS, recipeRequired=False, files=files,
                  conversions=[dict(report=r, geometry=g) for _, r, g in conversions.values()],
                  unboundSourceVariants=sorted(set(src.values())-{r['sourceEntry'] for r in files}),
                  limitations=['Deterministic native rim finish approximation; matte preferred; source finish detail lost',
                               'Motion/morph behaviour requires gameplay verification'])
    (output / 'source-wheels.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


def audit(report, own):
    own = Path(own)
    rows = report.get('files', [])
    actual = {p.relative_to(own).as_posix() for p in own.rglob('*.modelbin') if role(p.name)}
    if not rows or {r['path'] for r in rows} != actual or len(rows) != len(actual):
        raise ValueError('Source stock wheel alias evidence differs')
    for row in rows:
        path = own / PurePosixPath(row['path'])
        if not path.resolve().is_relative_to(own.resolve()) or not row['sourceEntry']:
            raise ValueError('Unsafe/missing source wheel provenance')
        if row['sourceDraws'] != row['outputDraws'] or row['checkedCorners'] <= 0:
            raise ValueError('Source wheel mesh completeness failed')
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Source wheel payload changed or regressed to donor')
