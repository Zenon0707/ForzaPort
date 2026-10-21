"""Track installed source identities independently of donor car IDs."""
from pathlib import Path
import json,os

def assert_new_source(root,db,source_media,allow_duplicate=False):
 if not allow_duplicate:
  incremental=Path(root)/'_forzaport-incremental.json'
  if incremental.is_file():
   for entry in json.loads(incremental.read_text()).get('imports',{}).values():
    if entry.get('source',{}).get('mediaName','').casefold()==source_media.casefold():
     row=db.execute('select MediaName from Data_Car where Id=?',(entry['carId'],)).fetchone()
     if row and row[0]==entry['mediaName']:raise ValueError('Source already installed by incremental Add Car; duplicate refused. Updating an existing import is not implemented.')
 path=Path(root)/'_forzaport-imports.json'
 if allow_duplicate or not path.is_file():return
 registry=json.loads(path.read_text());entry=registry.get('imports',{}).get(source_media)
 if entry:
  row=db.execute('select MediaName from Data_Car where Id=?',(entry['carId'],)).fetchone()
  if row and row[0]==entry['mediaName']:raise ValueError('Source already installed as '+entry['mediaName']+' (car '+str(entry['carId'])+'). Keep its identity for an update; duplicate allocation refused. Explicit prototype experiments can use --allow-duplicate-prototype.')

def record_install(root,source_media,cid,media):
 if not source_media:return
 path=Path(root)/'_forzaport-imports.json';registry=json.loads(path.read_text()) if path.is_file() else {'version':1,'imports':{}}
 registry.setdefault('imports',{})[source_media]=dict(carId=cid,mediaName=media)
 temp=path.with_suffix('.json.tmp');temp.write_text(json.dumps(registry,indent=2));os.replace(temp,path)
