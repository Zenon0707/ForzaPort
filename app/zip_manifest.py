"""Register overlay ZIP assets with FH2's native zipmanifest without editing the base manifest.

The game reads ZIP archives through the manifest virtual filesystem.  Loose files
under mediapc are overlaid directly, but a new archive is invisible until it has
a manifest entry whose central-directory offset/size/count match the archive.
The base media/zipmanifest.xml is immutable; mediapc/zipmanifest.xml is a full
overlay copy so unrelated native and imported entries survive.
"""
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

BASE_MANIFEST = 'media/zipmanifest.xml'
OVERLAY_MANIFEST = 'mediapc/zipmanifest.xml'
_ENTRY_ATTRS = ('version', 'path', 'priority', 'dirstart', 'dirsize', 'direntries')


class ManifestError(ValueError):
    """Raised when a native or overlay manifest cannot be changed safely."""


def _eocd(data):
    start = max(0, len(data) - 22 - 65535)
    pos = data.rfind(b'PK\x05\x06', start)
    while pos >= start:
        if pos + 22 <= len(data):
            comment = struct.unpack_from('<H', data, pos + 20)[0]
            if pos + 22 + comment == len(data):
                return pos
        pos = data.rfind(b'PK\x05\x06', start, pos)
    raise ManifestError('ZIP end-of-central-directory record missing')


def central_directory(path):
    """Return exact dirstart/dirsize/direntries used by the native manifest."""
    path = Path(path)
    data = path.read_bytes()
    eocd = _eocd(data)
    disk, cd_disk, entries_disk, entries_total, cd_size, cd_start, _ = struct.unpack_from('<HHHHIIH', data, eocd + 4)
    if disk or cd_disk or entries_disk != entries_total:
        raise ManifestError('Multi-disk or incomplete ZIP is unsupported: ' + str(path))
    if entries_total in (0xFFFF,) or cd_size == 0xFFFFFFFF or cd_start == 0xFFFFFFFF:
        raise ManifestError('ZIP64 archives are unsupported: ' + str(path))
    if cd_start + cd_size != eocd:
        raise ManifestError('ZIP central-directory bounds mismatch: ' + str(path))
    if cd_start + 4 > len(data) or data[cd_start:cd_start + 4] != b'PK\x01\x02':
        raise ManifestError('ZIP central-directory signature missing: ' + str(path))
    pos = cd_start
    names = set()
    for _ in range(entries_total):
        if pos + 46 > eocd or data[pos:pos + 4] != b'PK\x01\x02':
            raise ManifestError('ZIP central-directory entry is truncated: ' + str(path))
        flags = struct.unpack_from('<H', data, pos + 8)[0]
        if flags & 0x1:
            raise ManifestError('Encrypted ZIP entries are unsupported: ' + str(path))
        name_len, extra_len, comment_len = struct.unpack_from('<HHH', data, pos + 28)
        header_offset = struct.unpack_from('<I', data, pos + 42)[0]
        name_start = pos + 46
        name_end = name_start + name_len
        if name_end + extra_len + comment_len > eocd:
            raise ManifestError('ZIP central-directory variable fields overrun: ' + str(path))
        name = data[name_start:name_end]
        folded = name.decode('utf-8', 'surrogateescape').casefold()
        if folded in names:
            raise ManifestError('Duplicate case-insensitive ZIP entry: ' + str(path) + ': ' + folded)
        names.add(folded)
        if header_offset + 30 > cd_start or data[header_offset:header_offset + 4] != b'PK\x03\x04':
            raise ManifestError('ZIP local header is missing or overlaps the directory: ' + str(path))
        local_name_len, local_extra_len = struct.unpack_from('<HH', data, header_offset + 26)
        local_name = data[header_offset + 30:header_offset + 30 + local_name_len]
        if local_name != name:
            raise ManifestError('ZIP local/central filename mismatch: ' + str(path) + ': ' + folded)
        if header_offset + 30 + local_name_len + local_extra_len > cd_start:
            raise ManifestError('ZIP local header overruns archive data: ' + str(path))
        pos = name_end + extra_len + comment_len
    if pos != cd_start + cd_size:
        raise ManifestError('ZIP central-directory entry count/size mismatch: ' + str(path))
    return dict(dirstart=str(cd_start), dirsize=str(len(data) - cd_start), direntries=str(entries_total))


def _canonical(entry):
    return tuple(str(entry.get(key, '')) for key in _ENTRY_ATTRS)


def _parse(path):
    path = Path(path)
    try:
        root = ET.fromstring(path.read_bytes())
    except (ET.ParseError, OSError) as exc:
        raise ManifestError('Invalid zipmanifest: ' + str(path)) from exc
    if root.tag != 'ZipFiles':
        raise ManifestError('Unsupported zipmanifest root: ' + str(path))
    version = root.get('version')
    if version is None:
        raise ManifestError('zipmanifest version missing: ' + str(path))
    entries = []
    for node in root.findall('Zip'):
        if set(node.attrib) != set(_ENTRY_ATTRS):
            raise ManifestError('Invalid zipmanifest entry attributes: ' + str(path))
        entries.append({key: node.get(key) for key in _ENTRY_ATTRS})
    return version, entries


def _validate_unique(entries, label):
    seen = {}
    for entry in entries:
        key = entry['path'].casefold()
        if not entry['path'] or not entry['path'].casefold().startswith('game:\\'):
            raise ManifestError('zipmanifest path is not a game virtual path: ' + label)
        if key in seen and _canonical(seen[key]) != _canonical(entry):
            raise ManifestError('Conflicting duplicate zipmanifest path: ' + label + ': ' + entry['path'])
        seen.setdefault(key, entry)


def render(version, entries):
    _validate_unique(entries, 'overlay')
    root = ET.Element('ZipFiles', {'version': str(version)})
    for entry in entries:
        ET.SubElement(root, 'Zip', {key: str(entry[key]) for key in _ENTRY_ATTRS})
    ET.indent(root, space='  ')
    body = ET.tostring(root, encoding='unicode')
    return ('<?xml version="1.0" encoding="utf-8"?>\n' + body + '\n').encode('utf-8-sig')


def load(path):
    return _parse(path)


def check_shared_routes(mount, require_locales=True):
    """Read-only setup gate: registered archives and shadow copies must agree."""
    import hashlib
    mount=Path(mount);overlay=mount/OVERLAY_MANIFEST
    _,entries=load(overlay if overlay.is_file() else mount/BASE_MANIFEST)
    result=[]
    for lang in ('en','gb'):
        relative='media/stripped/stringtables/'+lang+'.zip';physical=mount/relative
        if not physical.is_file():
            if require_locales:raise ManifestError('Required native locale archive missing: '+relative)
            continue
        target=virtual_path(relative);matches=[e for e in entries if e['path'].casefold()==target.casefold()]
        if len(matches)!=1:raise ManifestError('Locale manifest registration is missing or ambiguous: '+target)
        actual=central_directory(physical)
        if any(str(matches[0][k])!=str(v) for k,v in actual.items()):
            raise ManifestError('Locale ZIP changed without matching manifest metadata: '+relative)
        shadow=mount/relative.replace('media/','mediapc/',1)
        if shadow.is_file() and hashlib.sha256(shadow.read_bytes()).digest()!=hashlib.sha256(physical.read_bytes()).digest():
            raise ManifestError('Different locale ZIPs under media and mediapc: '+lang+'.zip. Use receipt-based recovery; no automatic overwrite is safe.')
        result.append(relative)
    return dict(status='SHARED_ARCHIVE_ROUTES_VERIFIED',checked=result,runtimeVerified=False)


def entry_for(zip_path, virtual_path, priority='80'):
    info = central_directory(zip_path)
    return dict(version='1', path=virtual_path, priority=str(priority), **info)


def virtual_path(relative):
    relative = Path(relative).as_posix().lstrip('/')
    # Extra Options mounts mediapc at the virtual game:\media root. The
    # manifest names the virtual archive, not its loose backing directory.
    if relative.lower().startswith('mediapc/'):
        relative = 'media/' + relative[len('mediapc/'):]
    return 'game:\\' + relative.replace('/', '\\').lower()


def install_path(logical, media):
    """Keep new archives in the runtime's loose mount; preserve locale routing.

    Native media is manifest-filtered: a new file existing on disk does not
    establish that the game can open it. mediapc is explicitly mounted by the
    supported runtime without hash filtering. Virtual references stay media.
    """
    logical = Path(logical).as_posix()
    lower = logical.lower()
    m = str(media).lower()
    if lower == 'mediapc/cars/' + m + '.zip':
        return 'mediapc/cars/' + m + '.zip'
    if lower == 'mediapc/cars/_library/scene/wheels/' + m + '.zip':
        return 'mediapc/cars/_library/scene/wheels/' + m + '.zip'
    if lower in ('mediapc/stripped/stringtables/en.zip', 'mediapc/stripped/stringtables/gb.zip'):
        return 'media/stripped/stringtables/' + Path(logical).name
    return logical


def _replace(entries, entry):
    key = entry['path'].casefold()
    matches = [e for e in entries if e['path'].casefold() == key]
    if matches and len({_canonical(e) for e in matches}) != 1:
        raise ManifestError('Conflicting duplicate zipmanifest path: ' + entry['path'])
    previous = matches[0] if matches else None
    if previous:
        entry = dict(entry, priority=entry.get('priority') or previous['priority'])
        first = entries.index(matches[0])
        entries[:] = [e for e in entries if e['path'].casefold() != key]
        entries.insert(first, entry)
    else:
        entries.insert(0, entry)
    return previous


def merge(base_path, overlay_path, replacements):
    """Return overlay bytes plus per-path ownership details.

    replacements is an iterable of (zip_path, virtual_path, owned, logical).
    """
    base_path = Path(base_path)
    overlay_path = Path(overlay_path)
    if not base_path.is_file():
        raise ManifestError('Native zipmanifest is missing: ' + str(base_path))
    version, base_entries = _parse(base_path)
    _validate_unique(base_entries, 'base')
    if overlay_path.is_file():
        overlay_version, current = _parse(overlay_path)
        if overlay_version != version:
            raise ManifestError('Overlay zipmanifest version differs from the native manifest')
        _validate_unique(current, 'overlay')
        current_keys = {e['path'].casefold() for e in current}
        missing = [e['path'] for e in base_entries if e['path'].casefold() not in current_keys]
        if missing:
            raise ManifestError('Overlay zipmanifest is incomplete; first missing entry: ' + missing[0])
    else:
        current = [{key: e[key] for key in _ENTRY_ATTRS} for e in base_entries]
    base_keys = {e['path'].casefold() for e in base_entries}
    details = []
    for zip_path, path, owned, logical in replacements:
        if not Path(zip_path).is_file():
            raise ManifestError('Archive to register is missing: ' + str(zip_path))
        entry = entry_for(zip_path, path)
        previous = _replace(current, entry)
        if owned and previous is not None and previous['path'].casefold() in base_keys:
            raise ManifestError('Owned archive path already belongs to the native manifest: ' + path)
        details.append(dict(path=path, entry=entry, previous=previous, owned=bool(owned), shared=not owned, logical=logical))
    _validate_unique(current, 'merged overlay')
    return render(version, current), details


def omit(base_path, overlay_path, removals, refreshes):
    """Remove owned entries and refresh shared entries; return None when equal to base."""
    base_path = Path(base_path)
    overlay_path = Path(overlay_path)
    if not overlay_path.is_file():
        raise ManifestError('Overlay zipmanifest is missing during undo: ' + str(overlay_path))
    version, base_entries = _parse(base_path)
    overlay_version, current = _parse(overlay_path)
    if overlay_version != version:
        raise ManifestError('Overlay zipmanifest version differs from the native manifest')
    _validate_unique(base_entries, 'base')
    _validate_unique(current, 'overlay')
    for removal in removals:
        key = removal['path'].casefold()
        matches = [e for e in current if e['path'].casefold() == key]
        if len(matches) != 1:
            raise ManifestError('Owned zipmanifest entry is missing or duplicated: ' + removal['path'])
        if _canonical(matches[0]) != _canonical(removal['entry']):
            raise ManifestError('Owned zipmanifest entry changed: ' + removal['path'])
        current.remove(matches[0])
    for refresh in refreshes:
        key = refresh['path'].casefold()
        matches = [e for e in current if e['path'].casefold() == key]
        if len(matches) != 1:
            raise ManifestError('Shared zipmanifest entry is missing or duplicated: ' + refresh['path'])
        new = refresh['entry']
        if _canonical(matches[0]) == _canonical(new):
            continue
        new = dict(new, priority=matches[0]['priority'])
        first = current.index(matches[0])
        current[first] = new
    _validate_unique(current, 'merged overlay')
    if sorted(map(_canonical, current)) == sorted(map(_canonical, base_entries)):
        return None
    return render(version, current)


def preflight(mount, media):
    """Fail before staging if the recipient cannot safely receive an overlay entry."""
    mount = Path(mount)
    base_path = mount / BASE_MANIFEST
    overlay_path = mount / OVERLAY_MANIFEST
    if not base_path.is_file():
        raise ManifestError('Native zipmanifest is missing: ' + str(base_path))
    version, base_entries = _parse(base_path)
    _validate_unique(base_entries, 'base')
    if overlay_path.is_file():
        overlay_version, current = _parse(overlay_path)
        if overlay_version != version:
            raise ManifestError('Overlay zipmanifest version differs from the native manifest')
        _validate_unique(current, 'overlay')
        overlay_keys = {e['path'].casefold() for e in current}
        missing = [e['path'] for e in base_entries if e['path'].casefold() not in overlay_keys]
        if missing:
            raise ManifestError('Overlay zipmanifest is incomplete; first missing entry: ' + missing[0])
    else:
        current = base_entries
    keys = {e['path'].casefold() for e in current}
    m = str(media).lower()
    for target in ('media/cars/' + m + '.zip', 'media/cars/_library/scene/wheels/' + m + '.zip'):
        path = virtual_path(target)
        if path.casefold() in keys:
            raise ManifestError('Archive path is already registered in the zipmanifest: ' + path)


def install_plan(mount, files, media):
    """Build the full overlay for staged archives and return receipt details."""
    files = Path(files)
    m = str(media)
    lower = m.lower()
    specs = [
        ('mediapc/cars/' + m + '.zip', True),
        ('mediapc/cars/_library/scene/wheels/' + m + '.zip', True),
        ('mediapc/stripped/stringtables/EN.zip', False),
        ('mediapc/stripped/stringtables/GB.zip', False),
    ]
    if not (files / specs[0][0]).is_file():
        raise ManifestError('Own car archive is missing from the staged package')
    replacements = []
    for logical, owned in specs:
        source = files / logical
        if not source.is_file():
            continue
        target = install_path(logical, lower)
        replacements.append((source, virtual_path(target), owned, logical))
    data, details = merge(Path(mount) / BASE_MANIFEST, Path(mount) / OVERLAY_MANIFEST, replacements)
    for detail in details:
        detail['physical'] = install_path(detail['logical'], lower)
    return dict(version=1, path=OVERLAY_MANIFEST, bytes=data, entries=details)


def undo_plan(mount, operation, refreshed):
    """Return new overlay bytes, or None when undo should remove the overlay."""
    manifest = operation.get('manifest')
    if not manifest:
        return None
    removals = []
    refreshes = []
    for detail in manifest.get('entries', []):
        if detail.get('owned'):
            removals.append(dict(path=detail['path'], entry=detail['entry']))
        else:
            logical = detail.get('logical')
            zip_path = refreshed.get(logical)
            if not zip_path and detail.get('physical'):
                zip_path = Path(mount) / detail['physical']
            if not zip_path or not Path(zip_path).is_file():
                raise ManifestError('Refreshed locale archive is missing during undo: ' + str(logical))
            refreshes.append(dict(path=detail['path'], entry=entry_for(zip_path, detail['path'])))
    return omit(Path(mount) / BASE_MANIFEST, Path(mount) / OVERLAY_MANIFEST, removals, refreshes)
