"""Recipient-relative import and guarded row-level undo; never launches games."""
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import time
import zipfile
from registration_delta import (DB,LOCALES,load,apply_database,effective,merge_strings,
    connect,schema,links,rows,counter,qi,rewrite_locale,digest,reseal)
from process_runner import run_process
import zip_manifest as manifests
from locale_layout import recorded_source, mirror_changes

def checked_destination(root,operation,relative):
    from install_package import inside,allowed
    path=inside(root/relative,root)
    if relative=='_forzaport-incremental.json':return path
    prefix='Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount/'
    if not relative.startswith(prefix):raise ValueError('Journal destination outside import scope')
    allowed(relative[len(prefix):],operation['mediaName'],operation['carId'])
    return path

def source_key(delta):
    source=delta['source'];media=source.get('mediaName')
    if not isinstance(media,str) or not media:raise ValueError('Source identity is required')
    return source.get('sourceGame','FH6')+':'+media.casefold()

def registry(root):
    p=Path(root)/'_forzaport-incremental.json'
    return json.loads(p.read_text()) if p.exists() else dict(version=1,imports={})

def historical_ids(root):
    """Do not recycle receipt-owned identities: saves survive import Undo."""
    root=Path(root).resolve();reserved={}
    paths=sorted((root/'_forzaport-backups').glob('incremental-*/receipt.json'))
    if len(paths)>10000:raise ValueError('Import history exceeds bounded identity scan')
    for path in paths:
        if path.stat().st_size>16*1024*1024:raise ValueError('Oversized import receipt')
        receipt=json.loads(path.read_text())
        if receipt.get('format')!='incremental-car-v1' or Path(receipt.get('root','')).resolve()!=root:continue
        for table,mapping in receipt.get('idMaps',{}).items():
            if not isinstance(mapping,dict) or any(type(v) is not int or v<0 for v in mapping.values()):raise ValueError('Invalid historical identity map')
            reserved.setdefault(table,set()).update(mapping.values())
        if type(receipt.get('carId')) is int:reserved.setdefault('Data_Car',set()).add(receipt['carId'])
    return reserved


def shared_snapshots(root,mount):
    from install_package import sha
    paths=[root/'_forzaport-incremental.json',mount/manifests.BASE_MANIFEST,mount/manifests.OVERLAY_MANIFEST]
    for relative in [DB,*LOCALES]:
        paths.extend([mount/relative,mount/relative.replace('mediapc/','media/',1)])
    return {p:sha(p) for p in paths}

def preflight(delta,root,mount):
    from install_package import inside,sha
    if source_key(delta) in registry(root)['imports']:raise ValueError('Source already imported; duplicate refused. Safe update is not implemented.')
    legacy=root/'_forzaport-imports.json'
    if legacy.exists():
        entries=json.loads(legacy.read_text()).get('imports',{})
        match=next((v for k,v in entries.items() if k.casefold()==delta['source']['mediaName'].casefold()),None)
        if match:
            with closing(connect(effective(mount,DB))) as db:
                if db.execute('SELECT 1 FROM Data_Car WHERE Id=? AND MediaName=?',(match['carId'],match['mediaName'])).fetchone():raise ValueError('Source already installed by the previous importer; duplicate refused')
    for item in delta['nativeFiles']:
        if not item['path'].startswith('media/') or item['path']==DB.replace('mediapc/','media/'):raise ValueError('Invalid native dependency')
        if sha(inside(mount/item['path'],mount))!=item['sha256']:raise ValueError('Required native game resource differs: '+item['path'])
    media=delta['mediaName']
    if any((mount/p).exists() for p in ['mediapc/cars/'+media.lower(),'mediapc/cars/'+media.lower()+'.fpsteering','mediapc/cars/'+media+'.zip','mediapc/cars/_library/scene/wheels/'+media+'.zip', 'media/cars/'+media.lower()+'.zip','media/cars/_library/scene/wheels/'+media.lower()+'.zip']):raise ValueError('Vehicle assets already exist; overwrite refused')
    manifests.preflight(mount,media)

def rebind_scene(own,delta,result,tool,work):
    if not tool or not Path(tool).is_file():raise ValueError('Select the matching prepared ModelProbe DLL for recipient-side scene ID binding')
    mapping=dict(donorMedia=delta['mediaName'],newMedia=delta['mediaName'],carId=result['carId'],
                 partIds={t:m for t,m in result['maps'].items() if t.startswith('List_Upgrade')},bodyOwners=result['maps'].get('Data_CarBody',{}))
    mapfile=work/'recipient-scene-map.json';mapfile.write_text(json.dumps(mapping))
    scene=own/(delta['mediaName']+'.carbin');output=work/'recipient.carbin'
    run_process(['dotnet',str(tool),'--clone-native-scene',str(scene),str(mapfile),str(output)],check=True,capture_output=True,timeout=60)
    shutil.copy2(output,scene)

def prepare(package,root,mount,work,tool):
    from package_validation import validate
    from asset_package import finalize
    validate(package);delta=load(package);preflight(delta,root,mount)
    staged=work/'package';shutil.copytree(package,staged);files=staged/'files';old=json.loads((staged/'package.json').read_text())
    if old.get('experimentalSteering'):
        from game_runtime import require_experimental
        require_experimental(root)
    tokens,strings=merge_strings(delta,mount,files)
    db=files/DB;db.parent.mkdir(parents=True,exist_ok=True)
    result=apply_database(delta,effective(mount,DB),db,tokens,reserved_ids=historical_ids(root))
    cid=result['carId'];oldid=delta['carId'];media=delta['mediaName'];own=files/'mediapc/cars'/media.lower()
    rebind_scene(own,delta,result,tool,work)
    experimental=None
    if old.get('experimentalSteering'):
        from experimental_steering import rebind,sidecar
        experimental=rebind(own,old['experimentalSteering'],result)
        sidecar(files,media,experimental)
    for path in list((files/'mediapc/stripped').rglob('Thumbnail_*')):
        if path.name.startswith('Thumbnail_'+str(oldid)+'_'):
            destination=path.with_name(path.name.replace('Thumbnail_'+str(oldid)+'_','Thumbnail_'+str(cid)+'_',1))
            if destination!=path:path.rename(destination)
    finalize(files,media,old.get('donorMedia',media))
    manifest=manifests.install_plan(mount,files,media)
    overlay=files/manifests.OVERLAY_MANIFEST;overlay.parent.mkdir(parents=True,exist_ok=True)
    overlay.write_bytes(manifest.pop('bytes'))
    # Reuse conversion contracts after rebinding every recipient-dependent proof.
    meta=json.loads(json.dumps(old));meta.pop('registrationDelta',None);meta.pop('packageFormat',None);meta['newCarId']=cid
    if experimental:meta['experimentalSteering']=experimental
    if 'categoryTranslation' in meta:meta['categoryTranslation']['targetCar']=cid
    from bodykit_adapter import rebind as rebind_visual_proofs
    rebind_visual_proofs(meta.get('sourceVisualUpgrades',{}),result['maps'])
    meta['stockWheelId']=result['maps'].get('List_Wheels',{}).get(str(old.get('stockWheelId')),old.get('stockWheelId'))
    # Reports below use original IDs as provenance; conversion contracts above use recipient IDs.
    (staged/'package.json').write_text(json.dumps(meta,indent=2));reseal(staged)
    validate(staged)
    receipt=dict(format='incremental-car-v1',sourceKey=source_key(delta),mediaName=media,carId=cid,
                 inserted=result['inserted'],idMaps=result['maps'],strings=strings,schema=delta['schema'],
                 displayName=meta.get('sourcePresentation',{}).get('name',media),source=delta['source'],sourcePackageSHA256=digest(package/'registration-delta.json'),manifest=manifest)
    return staged,receipt

def commit_files(root,mount,changes,operation,expected=None):
    """Journal all DB/assets/locales/registry writes, including rollback on failure.

    Individual replacements are atomic. A process crash leaves the INSTALLING
    journal for recovery; subsequent operations refuse until recovery is performed.
    """
    from install_package import sha,inside,prune_empty
    backup=root/'_forzaport-backups'/('incremental-'+str(time.time_ns()));backup.mkdir(parents=True)
    from receipt_history import next_operation
    from datetime import datetime,timezone
    journal=dict(operation,status='PREPARING',root=str(root),files=[],operationNumber=next_operation(root),createdAtUTC=datetime.now(timezone.utc).isoformat())
    for destination,source in changes:
        destination=inside(destination,root);relative=destination.relative_to(root).as_posix();checked_destination(root,operation,relative)
        before=sha(destination);after=sha(source) if source is not None else None
        if expected is not None and destination in expected and before!=expected[destination]:raise RuntimeError('Recipient changed before commit: '+relative)
        saved=backup/'before'/relative
        if before:
            saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(destination,saved)
            if sha(saved)!=before:raise ValueError('Backup hash mismatch')
        journal['files'].append(dict(path=relative,before=before,after=after))
    receipt=backup/'receipt.json';journal['status']='INSTALLING';receipt.write_text(json.dumps(journal,indent=2));done=[]
    try:
        for (destination,source),item in zip(changes,journal['files']):
            if sha(destination)!=item['before']:raise RuntimeError('Recipient changed during commit')
            done.append(item);destination.parent.mkdir(parents=True,exist_ok=True)
            if source is None:destination.unlink(missing_ok=True);prune_empty(destination.parent,mount)
            else:
                temp=destination.with_name(destination.name+'.forzaport-incremental')
                try:shutil.copy2(source,temp);os.replace(temp,destination)
                finally:temp.unlink(missing_ok=True)
            if sha(destination)!=item['after']:raise RuntimeError('Recipient commit hash mismatch')
        journal['status']='INSTALLED_RUNTIME_UNPROVEN' if operation.get('action')!='undo' else 'UNDO_COMPLETE'
        receipt.write_text(json.dumps(journal,indent=2))
    except BaseException:
        for item in reversed(done):
            destination=root/item['path']
            if sha(destination)==item['before']:continue
            if item['before']:
                destination.parent.mkdir(parents=True,exist_ok=True)
                temp=destination.with_name(destination.name+'.forzaport-restore');shutil.copy2(backup/'before'/item['path'],temp);os.replace(temp,destination)
            else:destination.unlink(missing_ok=True);prune_empty(destination.parent,mount)
        journal['status']='FAILED_ROLLED_BACK';receipt.write_text(json.dumps(journal,indent=2));raise
    return receipt

def no_pending(root):
    for path in (root/'_forzaport-backups').glob('incremental-*/receipt.json'):
        if json.loads(path.read_text()).get('status')=='INSTALLING':raise RuntimeError('Interrupted incremental operation needs recovery: '+str(path))

def recover(receipt,root):
    """Restore an interrupted journal only when no later edits can be overwritten."""
    from install_package import inside,sha,closed,prune_empty
    receipt=inside(receipt,root/'_forzaport-backups');operation=json.loads(receipt.read_text())
    if operation.get('status')!='INSTALLING' or Path(operation['root']).resolve()!=root:raise ValueError('Not an interrupted operation for this target')
    if operation.get('format')=='incremental-undo-v1' and 'mediaName' not in operation:
        prior=inside(Path(operation['importReceipt']),root/'_forzaport-backups');original=json.loads(prior.read_text())
        if original.get('format')!='incremental-car-v1' or Path(original['root']).resolve()!=root:raise ValueError('Invalid original import receipt')
        operation.update(mediaName=original['mediaName'],carId=original['carId'])
    checked=[]
    for row in operation['files']:
        destination=checked_destination(root,operation,row['path']);backup=inside(receipt.parent/'before'/row['path'],receipt.parent)
        if sha(destination) not in (row['before'],row['after']):raise ValueError('Later changes block recovery: '+row['path'])
        if row['before'] and sha(backup)!=row['before']:raise ValueError('Recovery backup integrity mismatch')
        checked.append((destination,backup,row))
    closed()
    for destination,backup,row in reversed(checked):
        if row['before']:
            destination.parent.mkdir(parents=True,exist_ok=True)
            temp=destination.with_name(destination.name+'.forzaport-recover');shutil.copy2(backup,temp);os.replace(temp,destination)
        else:destination.unlink(missing_ok=True);prune_empty(destination.parent,root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount')
    operation['status']='RECOVERED_ROLLED_BACK';receipt.write_text(json.dumps(operation,indent=2));print('Interrupted import restored; no saves changed.')

def run(package,root,mount,mode,tool):
    from install_package import closed,sha,allowed,inside
    from game_runtime import check as check_game_runtime
    check_game_runtime(root)
    no_pending(root)
    # Work remains on the target volume, outside game content; original payload is immutable.
    with tempfile.TemporaryDirectory(prefix='_forzaport-stage-',dir=root) as temp:
        snapshots=shared_snapshots(root,mount)
        staged,operation=prepare(package,root,mount,Path(temp),tool)
        print(json.dumps(dict(status='RECIPIENT_REBASE_VERIFIED',carId=operation['carId'],mediaName=operation['mediaName'],namespaces=len(operation['idMaps']),runtimeVerified=False)))
        if mode=='verify':return
        closed()
        if any(sha(p)!=value for p,value in snapshots.items()):raise RuntimeError('Recipient database/locales/history changed during staging; retry')
        meta=json.loads((staged/'package.json').read_text());payload=json.loads((staged/'payload.json').read_text());changes=[]
        # validate(staged) has proved byte-for-byte equality and completeness of
        # loose staging assets versus the finalized car ZIP. Deploy only the
        # archive, like native cars: a high-priority loose duplicate can select
        # the folder volume's file-open path instead of the archive volume.
        # Keep loose staging files for conversion diagnostics, never as a second
        # competing runtime representation. Old receipts still undo their files.
        own_prefix='mediapc/cars/'+operation['mediaName'].lower()+'/'
        for row in payload:
            if row['path'].replace('\\','/').lower().startswith(own_prefix):continue
            target=manifests.install_path(row['path'],operation['mediaName'])
            allowed(target,operation['mediaName'],operation['carId']);destination=inside(mount/target,mount)
            if row['path'] not in [DB,*LOCALES,manifests.OVERLAY_MANIFEST] and destination.exists():raise ValueError('Unrelated asset overwrite refused: '+row['path'])
            changes.append((destination,staged/'files'/row['path']))
            if row['path'] in LOCALES:
                changes.append((inside(mount/row['path'],mount),staged/'files'/row['path']))
        history=registry(root);entry=dict(carId=operation['carId'],mediaName=operation['mediaName'],source=operation['source'])
        if meta.get('experimentalSteering'):entry['experimentalSteering']=True
        history['imports'][operation['sourceKey']]=entry;reg=Path(temp)/'registry.json';reg.write_text(json.dumps(history,indent=2));changes.append((root/'_forzaport-incremental.json',reg))
        expected=dict(snapshots)
        for destination,_ in changes:
            if destination not in expected:expected[destination]=None
        operation['action']='import';receipt=commit_files(root,mount,changes,operation,expected)
        print('Added car; unrelated database rows preserved. Receipt: '+str(receipt)+'. No launch/save changes.')

def remove_strings(data,items):
    """Remove owned keys while preserving all unrelated string identities/values."""
    from string_table_codec import read,hash16
    a=read(data);keys=set()
    for name,value in items.items():
        k=hash16(name)
        if a['names'].get(k)!=name or a['values'].get(k)!=value:raise ValueError('Imported localization was changed; undo refused')
        keys.add(k)
    entries=[r for r in a['entries'][:-1] if r[0] not in keys]+[a['entries'][-1]];records=[r for r in a['records'] if r[0] not in keys];order=[k for k in a['order'] if k not in keys]
    import struct
    c0=struct.pack('<II',8+6*len(entries)+len(a['pool']),len(entries)-1)+b''.join(struct.pack('<HI',*r) for r in entries)+a['pool']
    c1=struct.pack('<II',8+8*len(records)+len(a['namespool']),len(records))+b''.join(struct.pack('<HHI',*r) for r in records)+a['namespool']
    c3=struct.pack('<II',8+2*len(order),len(order))+struct.pack('<'+'H'*len(order),*order)
    header=bytearray(data[:36]);pos=36;chunks=[c0,c1,a['chunks'][2],c3]
    for i,c in enumerate(chunks):struct.pack_into('<I',header,20+4*i,pos);pos+=len(c)
    result=bytes(header)+b''.join(chunks);check=read(result)
    if check['values']!={k:v for k,v in a['values'].items() if k not in keys}:raise ValueError('Unrelated localization changed')
    return result

def undo(receipt,root,mount,confirm_unused=False):
    from install_package import closed,inside,sha
    no_pending(root);receipt=inside(receipt,root/'_forzaport-backups');operation=json.loads(receipt.read_text())
    if operation['format']!='incremental-car-v1' or Path(operation['root']).resolve()!=root:raise ValueError('This is not a car installation receipt for the selected game folder. Choose the installed car in Undo history.')
    if operation['status']!='INSTALLED_RUNTIME_UNPROVEN':raise ValueError('This import is not active (status: '+operation['status']+'). It may already have been removed. Choose an Installed entry in Undo history; completed Undo records cannot be undone again.')
    if not confirm_unused:raise ValueError('Undo requires explicit confirmation that this car is not owned/referenced by any save or other mod. Saves are not parsed or edited.')
    history=registry(root);expected=history['imports'].get(operation['sourceKey'])
    if not expected or expected['carId']!=operation['carId']:raise ValueError('Import history differs')
    closed()
    with tempfile.TemporaryDirectory(prefix='_forzaport-undo-',dir=root) as temp:
        snapshots=shared_snapshots(root,mount)
        work=Path(temp);database=work/'gamedbRC.slt';current=effective(mount,DB)
        with closing(connect(current)) as src,closing(sqlite3.connect(database)) as dst:
            if schema(src)!=operation['schema']:raise ValueError('Recipient schema changed; undo refused')
            src.backup(dst);owned=operation['inserted'];all_tables=schema(src)
            for table,items in owned.items():
                current_rows=rows(src,table)
                if any(row not in current_rows for row in items):raise ValueError('Imported row changed; undo refused: '+table)
            # Refuse dependencies from later imports/mods, even where SQLite has no FK.
            from string_table_codec import hash16
            owned_tokens={'_&'+str(hash16(Path(member).stem)<<16|hash16(name)) for members in operation['strings'].values() for member,items in members.items() for name in items}
            for table in all_tables:
                for row in rows(src,table):
                    if row in owned.get(table,[]):continue
                    if any(isinstance(v,str) and (v in owned_tokens or ('/cars/'+operation['mediaName'].lower()+'/') in v.replace('\\','/').lower()) for v in row.values()):raise ValueError('Imported localization/assets referenced by another database row: '+table)
                    for col,(target,pk) in links(src,table).items():
                        if any(r[pk]==row[col] for r in owned.get(target,[])):raise ValueError('Car import is referenced by another record: '+table+'.'+col)
            before={t:counter(src,t) for t in all_tables};fk=Counter(src.execute('PRAGMA foreign_key_check'))
            with dst:
                for table,items in owned.items():
                    seen=set()
                    for row in items:
                        identity=json.dumps(row,sort_keys=True)
                        if identity in seen:continue
                        seen.add(identity);multiplicity=sum(r==row for r in items)
                        query=' AND '.join(qi(c)+' IS ?' for c in row);values=list(row.values())
                        if dst.execute('SELECT count(*) FROM '+qi(table)+' WHERE '+query,values).fetchone()[0]!=multiplicity:raise ValueError('Imported row changed; undo refused: '+table)
                        dst.execute('DELETE FROM '+qi(table)+' WHERE '+query,values)
                for table in all_tables:
                    expected=before[table]-Counter(tuple(r.values()) for r in owned.get(table,[]))
                    if counter(dst,table)!=expected:raise ValueError('Undo changed unrelated rows')
                if Counter(dst.execute('PRAGMA foreign_key_check'))-fk:raise ValueError('Undo creates dangling foreign keys')
                if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Undo database integrity failed')
        changes=[(mount/DB,database)];refreshed={}
        for relative,members in operation['strings'].items():
            source=recorded_source(operation,mount,relative);target=work/relative;target.parent.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(source) as z:changed={member:remove_strings(z.read(member),items) for member,items in members.items()}
            rewrite_locale(source,target,changed)
            if operation.get('manifest'):
                changes.extend(mirror_changes(mount,relative,target));refreshed[relative]=target
            else:changes.append((mount/relative,target))
        prefix='Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount/'
        for row in operation['files']:
            relative=row['path']
            if not relative.startswith(prefix):continue
            rel=relative[len(prefix):]
            locale_targets=[manifests.install_path(p,operation['mediaName']) for p in LOCALES]
            if rel in [DB,*LOCALES,manifests.OVERLAY_MANIFEST,manifests.BASE_MANIFEST,*locale_targets]:continue
            destination=checked_destination(root,operation,relative)
            if row['before'] is not None or sha(destination)!=row['after']:raise ValueError('Imported asset changed; undo refused')
            changes.append((destination,None))
            snapshots[destination]=row['after']
        if operation.get('manifest'):
            overlay=manifests.undo_plan(mount,operation,refreshed);destination=mount/manifests.OVERLAY_MANIFEST
            if overlay is None:changes.append((destination,None))
            else:
                path=work/'zipmanifest.xml';path.write_bytes(overlay);changes.append((destination,path))
        history['imports'].pop(operation['sourceKey']);reg=work/'registry.json';reg.write_text(json.dumps(history,indent=2));changes.append((root/'_forzaport-incremental.json',reg))
        if any(sha(p)!=value for p,value in snapshots.items()):raise RuntimeError('Recipient changed during undo staging; retry')
        result=commit_files(root,mount,changes,dict(format='incremental-undo-v1',action='undo',mediaName=operation['mediaName'],carId=operation['carId'],importReceipt=str(receipt)),snapshots)
        operation['status']='ROLLED_BACK_INCREMENTALLY';receipt.write_text(json.dumps(operation,indent=2));print('Undid this car only; later imports preserved. Receipt: '+str(result))
