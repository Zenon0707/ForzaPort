"""Verify/install a sealed ForzaPort native-clone package, or roll back a receipt. No launch or save writes."""
from process_runner import run_process
from pathlib import Path
import argparse,json,hashlib,sqlite3,subprocess,os,shutil,re,time
from contextlib import contextmanager,closing

@contextmanager
def target_lock(root,recover_stale=False):
 lock=root/'_forzaport-install.lock'
 if recover_stale and lock.exists():
  pid=int(lock.read_text())
  if process_alive(pid):raise RuntimeError('Another installer still owns the target lock')
  lock.unlink()
 fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 try:
  os.write(fd,str(os.getpid()).encode('ascii'));os.close(fd);fd=None
  yield
 finally:
  if fd is not None:os.close(fd)
  lock.unlink()

def process_alive(pid):
 if pid<=0:raise ValueError('Invalid installer lock PID')
 if os.name=='nt':
  import ctypes
  from ctypes import wintypes
  api=ctypes.WinDLL('kernel32',use_last_error=True)
  api.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];api.OpenProcess.restype=wintypes.HANDLE
  api.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)];api.GetExitCodeProcess.restype=wintypes.BOOL
  api.CloseHandle.argtypes=[wintypes.HANDLE]
  handle=api.OpenProcess(0x1000,False,pid)
  if not handle:
   # Invalid PID means exited. Access denied/unknown failures must not break a live lock.
   return ctypes.get_last_error()!=87
  try:
   code=wintypes.DWORD()
   return not api.GetExitCodeProcess(handle,ctypes.byref(code)) or code.value==259
  finally:api.CloseHandle(handle)
 try:os.kill(pid,0)
 except ProcessLookupError:return False
 except PermissionError:return True
 return True

def prune_empty(path,stop):
 while path!=stop and path.is_relative_to(stop):
  try:path.rmdir()
  except OSError:break
  path=path.parent

def dependencies(meta,mount):
 baseline=meta.get('baselineDatabasePath','mediapc/stripped/gamedbRC.slt')
 if baseline not in ('mediapc/stripped/gamedbRC.slt','media/stripped/gamedbRC.slt'):raise ValueError('Unsupported baseline database path')
 if baseline.startswith('media/') and (mount/'mediapc/stripped/gamedbRC.slt').exists():raise RuntimeError('Target overlay appeared since native-baseline build; rebuild the package')
 if sha(mount/baseline)!=meta['baselineDatabaseSHA256']:raise RuntimeError('Target DB changed since build; rebuild the package')
 for r in meta.get('baselineTargets',[]):
  if sha(inside(mount/r['path'],mount))!=r['sha256']:raise RuntimeError('Update destination changed: '+r['path'])
 for r in meta.get('dependencyFiles',[]):
  if sha(inside(mount/r['path'],mount))!=r['sha256']:raise RuntimeError('Build dependency changed: '+r['path'])

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def closed():
 r=run_process(['powershell','-NoProfile','-Command','@(Get-Process azimuth,forza_durango_release_final -ErrorAction SilentlyContinue).Count'],capture_output=True,text=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
 if r.stdout.strip()!='0':raise RuntimeError('Game is running; finish testing and close it normally')
def inside(p,root):
 p=p.resolve()
 if not p.is_relative_to(root):raise ValueError('Path escapes target root')
 return p
def allowed(path,media,cid):
 p=Path(path);v=p.as_posix().lower()
 if p.is_absolute() or '..' in p.parts or ':' in v:raise ValueError('Unsafe payload path')
 if v.startswith('mediapc/cars/'+media.lower()+'/'):return
 if v=='mediapc/cars/'+media.lower()+'.fpsteering':return
 if v in ('mediapc/cars/'+media.lower()+'.zip','mediapc/cars/_library/scene/wheels/'+media.lower()+'.zip'):return
 if v in ('media/cars/'+media.lower()+'.zip','media/cars/_library/scene/wheels/'+media.lower()+'.zip'):return
 if v=='mediapc/zipmanifest.xml':return
 if v=='mediapc/stripped/gamedbrc.slt':return
 if v in ['mediapc/stripped/stringtables/en.zip','mediapc/stripped/stringtables/gb.zip']:return
 if v in ['media/stripped/stringtables/en.zip','media/stripped/stringtables/gb.zip']:return
 if re.fullmatch(r'mediapc/stripped/rc0(?:hires)?/thumbnail_'+str(cid)+r'_(big|small)\.swatchbin',v):return
 raise ValueError('Payload path outside own-car/shared manifest allowlist: '+v)

def validate_undo_selection(receipt):
 if receipt.get('format')=='incremental-undo-v1':
  raise ValueError('This receipt records an undo, not an installed car. An UNDO_COMPLETE receipt needs no further undo. To add the car again, select its converted ZIP on Convert and choose Add package to game.')
def main():
 # Hold one target-wide lock across preflight, backup and mutation.
 if len(__import__('sys').argv)>1 and __import__('sys').argv[1] in ('install','rollback','recover'):
  argv=__import__('sys').argv
  root=Path(argv[argv.index('--test-root')+1]).resolve()
  with target_lock(root,recover_stale=argv[1]=='recover'):return run()
 return run()

def run():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['verify','install','rollback','recover']);p.add_argument('--package',type=Path);p.add_argument('--test-root',type=Path,required=True);p.add_argument('--receipt',type=Path);p.add_argument('--tool',type=Path);p.add_argument('--confirm-unused-car',action='store_true');a=p.parse_args();root=a.test_root.resolve();mount=inside(root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount',root)
 if not(root/'azimuth.exe').is_file() or not mount.is_dir():raise ValueError('Select an existing Azimuth test root')
 if a.mode=='recover':
  if not a.receipt:raise ValueError('Receipt required for recovery')
  from incremental_install import recover
  return recover(a.receipt,root)
 if a.mode=='rollback' and a.receipt:
  receipt=inside(a.receipt,root/'_forzaport-backups')
  selected=json.loads(receipt.read_text());validate_undo_selection(selected)
  if selected.get('format')=='incremental-car-v1':
   from incremental_install import undo
   return undo(receipt,root,mount,a.confirm_unused_car)
 if a.mode!='rollback' and a.package and json.loads((a.package/'package.json').read_text()).get('packageFormat')=='incremental-car-v1':
  from incremental_install import run as incremental_run
  return incremental_run(a.package.resolve(),root,mount,a.mode,a.tool)
 if a.mode=='rollback':
  if not a.receipt:raise ValueError('receipt required')
  receipt=inside(a.receipt,root/'_forzaport-backups');m=json.loads(receipt.read_text());backup=receipt.parent
  if Path(m['root']).resolve()!=root:raise ValueError('Receipt target differs')
  closed()
  registry=m.get('registry')
  if registry:
   if sha(root/'_forzaport-imports.json')!=registry['after']:raise RuntimeError('Import history changed; refusing rollback')
   if registry['before'] and sha(backup/'registry-before.json')!=registry['before']:raise ValueError('Import history backup hash mismatch')
  for r in m['files']:
   allowed(r['path'],m['mediaName'],m['carId']);t=inside(mount/r['path'],mount)
   if sha(t)!=r['after']:raise RuntimeError('Newer changes exist; refusing rollback: '+r['path'])
   if r['before'] and sha(inside(backup/'files'/r['path'],backup))!=r['before']:raise ValueError('Backup hash mismatch')
  for r in reversed(m['files']):
   t=inside(mount/r['path'],mount)
   if r['before']:
    temp=t.with_name(t.name+'.forzaport-rollback');shutil.copy2(backup/'files'/r['path'],temp);os.replace(temp,t)
   else:t.unlink();prune_empty(t.parent,mount)
  if registry:
   dest=root/'_forzaport-imports.json'
   if registry['before']:
    temp=dest.with_suffix('.rollback.tmp');shutil.copy2(backup/'registry-before.json',temp);os.replace(temp,dest)
   else:dest.unlink(missing_ok=True)
  (backup/'rollback.json').write_text(json.dumps({'status':'ROLLED_BACK','files':len(m['files'])},indent=2));print('Rolled back; no game launch or save changes');return
 if not a.package:raise ValueError('package required')
 from game_runtime import check as check_game_runtime
 check_game_runtime(root)
 package=a.package.resolve();meta=json.loads((package/'package.json').read_text());rows=json.loads((package/'payload.json').read_text());media=meta['newMedia'];cid=meta['newCarId'];targets=set()
 if meta.get('automaticStock') or meta.get('stockUpdates') or meta.get('requiredGeometry'):
  from package_validation import validate
  validate(package)
 if meta.get('automaticBuildState') not in (None,'COMPLETE'):raise ValueError('Automatic source build is incomplete')
 if 'adapterBuildState' in meta:
  if meta['adapterBuildState']!='COMPLETE' or not meta.get('adapterValidationSHA256') or sha(package/'adapter-validation.json')!=meta['adapterValidationSHA256']:raise ValueError('Adapter build is incomplete or its validation report changed')
  from package_validation import validate
  validate(package)
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid media identity')
 for r in rows:
  allowed(r['path'],media,cid);key=r['path'].lower()
  if key in targets:raise ValueError('Duplicate case-folded target')
  targets.add(key);s=inside(package/'files'/r['path'],package)
  if sha(s)!=r['sha256']:raise ValueError('Payload hash mismatch: '+r['path'])
  if r['path'].replace('\\','/').lower().startswith('mediapc/cars/'):
   from model_contract import validate_payload_model
   validate_payload_model(s)
 dependencies(meta,mount)
 db=mount/meta.get('baselineDatabasePath','mediapc/stripped/gamedbRC.slt')
 own=mount/'mediapc/cars'/media.lower()
 if meta.get('operation') in ('update-assets','update-labels','update-calibration','update-repair','update-visual-choices','update-source-visual'):
  if not own.is_dir():raise RuntimeError('Installed own-car folder missing')
  for r in rows:
   v=r['path'].lower()
   if meta.get('operation')=='update-labels':
    if v in ('mediapc/stripped/stringtables/en.zip','mediapc/stripped/stringtables/gb.zip'):
     from label_update import validate_locale
     validate_locale(mount/r['path'],package/'files'/r['path'],'IDS_Port_'+media,meta['labelValue'])
    else:
     source_id=meta.get('thumbnailSourceId');match=re.fullmatch(r'mediapc/stripped/(rc0(?:hires)?)/thumbnail_'+str(cid)+r'_(big|small)\.swatchbin',v)
     if not isinstance(source_id,int) or source_id<=0 or source_id==cid or not match:raise ValueError('Label update cannot change unrelated files')
     source_rel=f'mediapc/stripped/{match[1]}/Thumbnail_{source_id}_{match[2]}.swatchbin'
     if sha(package/'files'/r['path'])!=sha(mount/source_rel):raise ValueError('Presentation thumbnail differs from explicit source')
   elif meta.get('operation') in ('update-calibration','update-repair','update-visual-choices','update-source-visual'):
    if v.startswith('mediapc/stripped/stringtables/'):raise ValueError('Calibration update cannot change locale archives')
   elif not (v.startswith('mediapc/cars/'+media.lower()+'/') or v in ('mediapc/cars/'+media.lower()+'.zip','mediapc/cars/_library/scene/wheels/'+media.lower()+'.zip')):raise ValueError('Asset update cannot change shared database, labels or thumbnails')
  snapshots=meta.get('baselineTargets',[])
  if {r['path'].lower() for r in snapshots}!=targets:raise ValueError('Asset update requires an exact destination snapshot')
  dependencies(meta,mount)
  with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
   if c.execute('select MediaName from Data_Car where Id=?',(cid,)).fetchone()!=(media,):raise ValueError('Installed update identity differs')
   if meta.get('operation') in ('update-calibration','update-repair','update-visual-choices','update-source-visual'):
    if meta.get('upgradeBuildState')!='COMPLETE':raise ValueError('Incomplete upgrade calibration')
    from upgrade_adapter import audit
    staged=package/'files/mediapc/stripped/gamedbRC.slt'
    with closing(sqlite3.connect(staged.as_uri()+'?mode=ro',uri=True)) as updated:
     if updated.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Upgrade database integrity failed')
     if meta.get('operation')=='update-source-visual':
      from source_visual_upgrades import audit as source_visual_audit
      source_visual_audit(c,updated,meta['sourceVisualUpgrades'],cid)
     elif meta.get('operation')=='update-visual-choices':
      from visual_upgrade_audit import audit as visual_audit
      visual_audit(c,updated,meta['visualChoices'],cid)
     elif meta.get('operation')=='update-repair':
      from repair_audit import audit as repair_audit
      repair_audit(c,updated,meta['repairTargets'],meta['motorRecovery'])
     else:audit(c,updated,meta['upgradeTargetCars'])
    archive=package/'files/mediapc/cars'/(media+'.zip')
    if archive.exists():
     import zipfile
     expected={p.relative_to(own).as_posix().lower():p for p in own.rglob('*') if p.is_file()}
     overlays=package/'files/mediapc/cars'/media.lower()
     if overlays.exists():expected.update({p.relative_to(overlays).as_posix().lower():p for p in overlays.rglob('*') if p.is_file()})
     with zipfile.ZipFile(archive) as z:
      entries={n.lower():n for n in z.namelist() if not n.endswith('/')}
      if len(entries)!=len(z.namelist()) or set(entries)!=set(expected):raise ValueError('Calibration own archive differs from loose file set')
      if any(z.read(entries[key])!=p.read_bytes() for key,p in expected.items()):raise ValueError('Calibration own archive differs from loose assets')
 else:
  if meta.get('operation') not in (None,'new-import'):raise ValueError('Unknown package operation')
  if own.exists() and any(own.rglob('*')):raise RuntimeError('Own-car folder already exists; refusing overwrite')
  staged=package/'files/mediapc/stripped/gamedbRC.slt';c=sqlite3.connect('file:'+staged.as_posix()+'?mode=ro',uri=True);assert c.execute('pragma integrity_check').fetchone()[0]=='ok';assert c.execute('select MediaName from Data_Car where Id=?',(cid,)).fetchone()==(media,);c.close()
  if meta.get('conversionContractVersion')==1:
   from conversion_contracts import audit as audit_contracts
   with closing(sqlite3.connect(staged.as_uri()+'?mode=ro',uri=True)) as checked:audit_contracts(meta,checked,package/'files/mediapc/cars'/media.lower())
 print(json.dumps(dict(status='VERIFIED',carId=cid,mediaName=media,files=len(rows),limits=meta['limitations']),indent=2))
 if a.mode=='verify':return
 closed();dependencies(meta,mount);backup=inside(root/'_forzaport-backups'/(media+'-'+str(time.time_ns())),root);backup.mkdir(parents=True,exist_ok=False);receipt=dict(root=str(root),mediaName=media,carId=cid,status='INSTALLING',files=[])
 for r in rows:
  t=inside(mount/r['path'],mount);old=sha(t);receipt['files'].append(dict(path=r['path'],before=old,after=r['sha256']))
  if old:
   dest=inside(backup/'files'/r['path'],backup);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(t,dest)
   if sha(dest)!=old:raise ValueError('Backup hash mismatch before install: '+r['path'])
 registry_path=root/'_forzaport-imports.json'
 registry_before=sha(registry_path)
 if registry_before:
  shutil.copy2(registry_path,backup/'registry-before.json')
  if sha(backup/'registry-before.json')!=registry_before:raise ValueError('Import history backup mismatch before install')
 receipt['registry']={'before':registry_before,'after':registry_before}
 (backup/'receipt.json').write_text(json.dumps(receipt,indent=2));done=[];temp=None
 try:
  dependencies(meta,mount)
  for r in receipt['files']:
   t=inside(mount/r['path'],mount)
   if sha(t)!=r['before']:raise RuntimeError('Destination changed during install')
   t.parent.mkdir(parents=True,exist_ok=True);temp=t.with_name(t.name+'.forzaport-staged');shutil.copy2(package/'files'/r['path'],temp);os.replace(temp,t);done.append(r)
   if sha(t)!=r['after']:raise RuntimeError('Installed hash mismatch')
 except Exception:
  if temp is not None:temp.unlink(missing_ok=True)
  for r in reversed(done):
   t=inside(mount/r['path'],mount)
   if r['before']:shutil.copy2(backup/'files'/r['path'],t)
   else:t.unlink(missing_ok=True);prune_empty(t.parent,mount)
  receipt['status']='FAILED_ROLLED_BACK';(backup/'receipt.json').write_text(json.dumps(receipt,indent=2));raise
 from import_registry import record_install
 source_media=meta.get('sourceCar',{}).get('mediaName') or (Path(meta['sourceProbe']).stem if meta.get('sourceProbe') else None)
 try:record_install(root,source_media,cid,media)
 except (OSError,ValueError) as e:print('Installed files verified, but import registry update failed: '+str(e))
 receipt['registry']['after']=sha(registry_path)
 receipt['sourceMedia']=source_media
 receipt['status']='INSTALLED_RUNTIME_UNPROVEN';(backup/'receipt.json').write_text(json.dumps(receipt,indent=2));print('Installed and hash verified. Receipt: '+str(backup/'receipt.json')+'. No launch or saves modified.')
if __name__=='__main__':main()
