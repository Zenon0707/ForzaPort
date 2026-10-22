"""Receipt-driven archive routing; localization ownership checks remain mandatory."""
from pathlib import Path
import hashlib
import zipfile


def stale_mirror_matches(source, mirror, owned):
    """Prove the shadow differs only by absence of receipt-owned string entries."""
    from string_table_codec import read,hash16
    with zipfile.ZipFile(source) as native,zipfile.ZipFile(mirror) as overlay:
        if set(native.namelist())!=set(overlay.namelist()):return False
        for member in native.namelist():
            a=native.read(member);b=overlay.read(member)
            if a==b:continue
            if member not in owned:return False
            x=read(a);y=read(b);keys={hash16(n) for n in owned[member]}
            if any(k in y['names'] or k in y['values'] for k in keys):return False
            for field in ('names','values'):
                if {k:v for k,v in x[field].items() if k not in keys}!=y[field]:return False
            if x['chunks'][2]!=y['chunks'][2]:return False
            if [k for k in x['order'] if k not in keys]!=y['order']:return False
    return True

LOCALES = ('mediapc/stripped/stringtables/EN.zip', 'mediapc/stripped/stringtables/GB.zip')
PREFIX = 'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount/'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).is_file() else None


def recorded_source(operation, mount, relative):
    """Use the recorded physical destination, never guess from file existence."""
    if relative not in LOCALES:
        raise ValueError('Unsupported shared localization path')
    details = [r for r in operation.get('manifest', {}).get('entries', []) if r.get('logical') == relative]
    if not details:
        if operation.get('manifest'):
            raise ValueError('Manifest receipt omits a localization destination')
        candidate = Path(mount) / relative
        return candidate if candidate.is_file() else Path(mount) / relative.replace('mediapc/', 'media/', 1)
    physical = relative.replace('mediapc/', 'media/', 1)
    if len(details) != 1 or details[0].get('physical') != physical:
        raise ValueError('Unsupported/ambiguous receipt localization routing')
    journal = [r for r in operation['files'] if r['path'] == PREFIX + physical]
    if len(journal) != 1:
        raise ValueError('Physical locale destination absent from receipt journal')
    source = Path(mount) / physical
    mirror = Path(mount) / relative
    # Candidate receipts can leave the old overlay shadowing a newly written native ZIP.
    # Accept that mirror only if it is byte-identical to the recorded pre-import archive.
    if mirror.is_file() and sha(mirror) not in (sha(source), journal[0].get('before')) and not stale_mirror_matches(source,mirror,operation.get('strings',{}).get(relative,{})):
        raise ValueError('Localization overlay changed independently; preserve it and review before undo')
    return source


def mirror_changes(mount, relative, staged):
    """Both lookup paths receive identical bytes in the same installer transaction."""
    if relative not in LOCALES:
        raise ValueError('Unsupported localization mirror')
    return [(Path(mount) / relative.replace('mediapc/', 'media/', 1), staged),
            (Path(mount) / relative, staged)]
