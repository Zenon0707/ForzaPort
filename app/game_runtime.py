"""Verified media-override dependency. Never patches an executable or launches FH2."""
import configparser
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

HOST_SHA256 = '78a5f635b3241918707b5acddeaa96bd59ccb3819490e9218ee152497ca73639'
TLS_SHA256 = 'd92ff5c173ec42c2f371d8d28a30c5535489f7f0dffa43363860cf1fe70ee695'
PROXY_SHA256 = 'd372b3a331c93cbbbf984d9a3b5df63836fdfb2aee26a10660c838c4806ff3d5'
LEGACY_PROXY_SHA256 = 'dd4085d4296fafb711874c57017a152f9c4aac6c95650b584f1e3da0c5c0d25a'

def experimental_hash():
    path=Path(__file__).with_name('experimental_runtime.json')
    if not path.is_file() and getattr(sys,'frozen',False):path=Path(sys._MEIPASS)/'experimental_runtime.json'
    return json.loads(path.read_text())['sha256'] if path.is_file() else None

def require_experimental(root):
    result=check(root)
    if not experimental_hash() or result['proxySHA256']!=experimental_hash():
        raise ValueError('This package uses experimental suspension limits. Enable Experimental suspension / steering in Settings and prepare its runtime first.')
    return result


def digest(path):
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def supported(root):
    root = Path(root).resolve()
    if digest(root / 'azimuth.exe') != HOST_SHA256:
        raise ValueError('Unsupported Azimuth. This runtime requires the exact 0.9.10 executable '
                         '(SHA-256 ' + HOST_SHA256 + '). 0.9.9 is unsupported. '
                         'Obtain the matching Azimuth release separately; ForzaPort does not replace game executables.')
    if digest(root / 'data/bin/azimuth-tls.dll') != TLS_SHA256:
        raise ValueError('Original Azimuth 0.9.10 data/bin/azimuth-tls.dll is missing or differs; '
                         'restore the matching distribution. ForzaPort never replaces this vendor DLL.')
    return root


def check(root):
    root = supported(root)
    proxy = digest(root / 'winmm.dll')
    if proxy is None or proxy not in (PROXY_SHA256, LEGACY_PROXY_SHA256, experimental_hash()):
        raise ValueError('Required ForzaPort media-override runtime is missing or differs. '
                         'Use Settings > Prepare FH2 runtime with the supplied Runtime folder. '
                         'Add Car writes mediapc assets which require this runtime.')
    ini = configparser.ConfigParser(inline_comment_prefixes=(';','#'))
    ini.read(root / 'FH2_ExtraOptions.ini', encoding='utf-8-sig')
    if not ini.getboolean('Global', 'Enabled', fallback=False) or not ini.getboolean('Files', 'EnableMediaOverrides', fallback=False):
        raise ValueError('FH2_ExtraOptions.ini must enable Global/Enabled and Files/EnableMediaOverrides. '
                         'Existing settings are preserved; enable these two options and check setup again.')
    return dict(status='RUNTIME_FILES_VERIFIED_GAMEPLAY_UNPROVEN', hostSHA256=HOST_SHA256,
                proxySHA256=proxy, version='Azimuth 0.9.10',
                profile='Official Extra Options 0.2.98' if proxy==PROXY_SHA256 else 'ForzaPort experimental steering on Extra Options 0.2.98' if proxy==experimental_hash() else 'Legacy ForzaPort custom 0.2.88; optional historical hooks retained',
                limitation='File checks do not prove the hook executed or the vehicle renders correctly')


def bundled_folder(experimental=False):
    base = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
    for parent in (base / 'Dependencies', base, base.parent / 'Dependencies', base.parent):
        candidate = parent / ('ExperimentalRuntime' if experimental else 'Runtime')
        if (candidate / 'winmm.dll').is_file():
            return candidate
    raise ValueError('Runtime folder is missing beside the application. Select the supplied Runtime folder.')


def install(root, payload, experimental=False):
    """Explicit GUI action: known host only; refuse other proxies; journal and undo separately."""
    from install_package import closed, target_lock
    root = supported(root)
    payload = Path(payload).resolve()
    wanted=experimental_hash() if experimental else PROXY_SHA256
    if not wanted or digest(payload / 'winmm.dll') != wanted:
        raise ValueError('Runtime payload hash differs from the preserved tested dependency')
    with target_lock(root):
        closed()
        current = digest(root / 'winmm.dll')
        if current not in (None, PROXY_SHA256, LEGACY_PROXY_SHA256, experimental_hash()):
            raise ValueError('Another winmm.dll already exists. Refusing to overwrite another mod; resolve that conflict first.')
        if current is not None and current==experimental_hash() and wanted!=current:
            from incremental_install import registry
            from roster_plan import MOUNT
            import re
            for imported in registry(root).get('imports',{}).values():
                media=imported.get('mediaName','')
                if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid active import identity')
                if imported.get('experimentalSteering') or (root/MOUNT/'mediapc/cars'/(media.lower()+'.fpsteering')).is_file():
                    raise ValueError('Undo experimental suspension imports before returning to the standard runtime; their steering limits depend on this runtime.')
        if current == wanted:
            try:return check(root) | dict(changed=False)
            except ValueError:pass
        backup = root / '_forzaport-backups' / ('runtime-' + str(time.time_ns()))
        backup.mkdir(parents=True)
        record = dict(format='forzaport-runtime-v1', root=str(root), status='PREPARING', files=[])
        receipt = backup / 'receipt.json'
        sources = {} if current==wanted else {'winmm.dll': payload / 'winmm.dll'}
        if not (root / 'FH2_ExtraOptions.ini').exists():
            config = backup / 'new.ini'
            # Explicitly disable optional changes; this setup exists for file routing.
            config.write_text('[Global]\nEnabled=1\n[Files]\nEnableMediaOverrides=1\n'
                              '[Content]\nUnlockDLC=0\nOfflineVIP=0\nUnlockTreasureMap=0\nUnlockStormIslandCars=0\n'
                              '[Frontend]\nSkipIntro=0\nGetInCarFromPauseMenu=0\nAllRimsCategory=0\n'
                              'EnableMarketplace=0\nEnableSocial=0\nEnableClubs=0\nEnableRivals=0\n'
                              '[PhotoMode]\nFreeCamera=0\n[Autodrive]\nEnabled=0\n[Profile]\nCustomGamerpic=0\n'
                              '[Compatibility]\nDisableParentalLocks=0\nDisableAzimuthSaveChecksums=0\n')
            sources['FH2_ExtraOptions.ini'] = config
        else:
            from runtime_config import enable_overrides
            original=(root/'FH2_ExtraOptions.ini').read_bytes();updated=enable_overrides(original)
            if original!=updated:
                config=backup/'new.ini';config.write_bytes(updated);sources['FH2_ExtraOptions.ini']=config
        for name, source in sources.items():
            row=dict(path=name, before=digest(root / name), after=digest(source))
            if row['before']:
                saved=backup/('before-'+name);shutil.copy2(root/name,saved);row['backup']=saved.name
                if digest(saved)!=row['before']:raise ValueError('Runtime backup verification failed')
            record['files'].append(row)
        record['status'] = 'INSTALLING'
        receipt.write_text(json.dumps(record, indent=2))
        try:
            for name, source in sources.items():
                row=next(r for r in record['files'] if r['path']==name)
                if digest(root/name)!=row['before']:raise RuntimeError('Runtime configuration changed during setup; retry')
                temporary = root / (name + '.forzaport-runtime-new')
                shutil.copy2(source, temporary)
                os.replace(temporary, root / name)
            result = check(root)
            record['status'] = 'INSTALLED'
            receipt.write_text(json.dumps(record, indent=2))
            return result | dict(changed=True, receipt=str(receipt))
        except BaseException:
            # Only newly created, hash-matching files may be removed.
            for row in record['files']:
                if digest(root / row['path']) == row['after']:
                    if row['before'] is None:(root / row['path']).unlink()
                    elif digest(backup/row['backup'])==row['before']:
                        shutil.copy2(backup/row['backup'],root/row['path'])
                (root / (row['path'] + '.forzaport-runtime-new')).unlink(missing_ok=True)
            record['status'] = 'ROLLED_BACK'
            receipt.write_text(json.dumps(record, indent=2))
            raise


def undo(root, receipt):
    from install_package import closed, target_lock, inside
    root = Path(root).resolve()
    receipt = inside(Path(receipt), root / '_forzaport-backups')
    record = json.loads(receipt.read_text())
    if record.get('format') != 'forzaport-runtime-v1' or record.get('root') != str(root) or record.get('status') not in ('INSTALLED','INSTALLING'):
        raise ValueError('Select an installed/interrupted ForzaPort runtime receipt')
    for row in record['files']:
        if row.get('path') not in ('winmm.dll','FH2_ExtraOptions.ini'):
            raise ValueError('Unsupported runtime receipt scope')
        if row.get('before') is not None:
            if row.get('backup')!='before-'+row['path'] or digest(receipt.parent/row['backup'])!=row['before']:
                raise ValueError('Runtime backup is missing or changed')
            if row['path']=='winmm.dll' and row['before'] not in (LEGACY_PROXY_SHA256,PROXY_SHA256,experimental_hash()):
                raise ValueError('Unsupported previous proxy identity')
    with target_lock(root):
        closed()
        if (root / '_forzaport-incremental.json').exists() and json.loads((root / '_forzaport-incremental.json').read_text()).get('imports'):
            raise ValueError('Undo imported cars first: installed cars depend on media overrides')
        if (root / '_forzaport-imports.json').exists() and json.loads((root / '_forzaport-imports.json').read_text()).get('imports'):
            raise ValueError('Legacy imports still depend on this runtime; preserve it')
        if any(digest(root / row['path']) not in (row['after'], None) for row in record['files']):
            raise ValueError('Runtime/config changed since installation; refusing removal')
        for row in record['files']:
            if row['before']:
                temporary=root/(row['path']+'.forzaport-runtime-restore')
                shutil.copy2(receipt.parent/row['backup'],temporary);os.replace(temporary,root/row['path'])
            else:(root / row['path']).unlink(missing_ok=True)
        record['status'] = 'ROLLED_BACK'
        receipt.write_text(json.dumps(record, indent=2))
    return dict(status='RUNTIME_REMOVED', receipt=str(receipt))
