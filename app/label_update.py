"""Replace one owned existing display label without changing database identities."""
import argparse,json,zipfile,copy,struct
from pathlib import Path
from string_table_codec import read,replace_values,hash16
from install_package import sha
from roster_plan import locate,MOUNT

def validate_locale(current,staged,name,value):
 with zipfile.ZipFile(current) as old,zipfile.ZipFile(staged) as new:
  if old.namelist()!=new.namelist() or len(set(old.namelist()))!=len(old.namelist()):raise ValueError('Locale member set changed')
  for member in old.namelist():
   a=old.read(member);b=new.read(member)
   if member!='Data_Car.str':
    if a!=b:raise ValueError('Unrelated locale member changed')
   elif b!=replace_values(a,{name:value}):raise ValueError('Unexpected locale string replacement')

def build(game,media,cid,value,output,thumbnail_source_id=None):
 import re,sqlite3
 from contextlib import closing
 if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Invalid identity')
 root=locate(game);mount=root/MOUNT;db=mount/'mediapc/stripped/gamedbRC.slt';out=Path(output)
 if out.exists():raise FileExistsError(out)
 name='IDS_Port_'+media
 with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as c:
  row=c.execute('select MediaName,DisplayName,ModelShort from Data_Car where Id=?',(cid,)).fetchone()
  if not row or row[0]!=media or any(int(x[2:])&65535!=hash16(name) for x in row[1:]):raise ValueError('Own label identity differs')
 files=out/'package/files';rows=[];targets=[]
 for lang in ['EN','GB']:
  rel='mediapc/stripped/stringtables/'+lang+'.zip';old=mount/rel;dest=files/rel;dest.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(old) as source,zipfile.ZipFile(dest,'w') as target:
   for entry in source.infolist():
    data=source.read(entry.filename);info=copy.copy(entry)
    if entry.filename=='Data_Car.str':data=replace_values(data,{name:value})
    extra=bytearray(info.extra);at=0;offset=target.fp.tell()+30+len(info.filename.encode('utf-8'))+len(extra)
    while at+4<=len(extra):
     tag,size=struct.unpack_from('<HH',extra,at)
     if tag==0x1123:struct.pack_into('<I',extra,at+4,offset)
     at+=4+size
    info.extra=bytes(extra);target.writestr(info,data)
  validate_locale(old,dest,name,value);rows.append(dict(path=rel,sha256=sha(dest),size=dest.stat().st_size));targets.append(dict(path=rel,sha256=sha(old)))
 dependencies=[]
 if thumbnail_source_id is not None:
  import shutil
  if not isinstance(thumbnail_source_id,int) or thumbnail_source_id<=0 or thumbnail_source_id==cid:raise ValueError('Invalid thumbnail source ID')
  for bucket in ['RC0','RC0HiRes']:
   for size in ['Big','Small']:
    source_rel=f'mediapc/stripped/{bucket}/Thumbnail_{thumbnail_source_id}_{size}.swatchbin';source_path=mount/source_rel
    if not source_path.is_file():continue
    rel=f'mediapc/stripped/{bucket}/Thumbnail_{cid}_{size}.swatchbin';dest=files/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source_path,dest)
    rows.append(dict(path=rel,sha256=sha(dest),size=dest.stat().st_size));targets.append(dict(path=rel,sha256=sha(mount/rel)));dependencies.append(dict(path=source_rel,sha256=sha(source_path)))
  if not dependencies:raise ValueError('Source thumbnails absent')
 meta=dict(operation='update-labels',newMedia=media,newCarId=cid,labelValue=value,baselineDatabaseSHA256=sha(db),baselineTargets=targets,limitations=['Owned EN/GB display label only; no database, save or model changes.'])
 if thumbnail_source_id is not None:meta.update(thumbnailSourceId=thumbnail_source_id,dependencyFiles=dependencies)
 (out/'package/package.json').write_text(json.dumps(meta,indent=2));(out/'package/payload.json').write_text(json.dumps(rows,indent=2));return out/'package'
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['game','media','value','output']:p.add_argument('--'+key,required=True)
 p.add_argument('--car-id',type=int,required=True);a=p.parse_args();print(build(a.game,a.media,a.car_id,a.value,a.output))
