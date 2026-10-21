"""Build a separate native donor clone and optional rigid source hood. Never installs or edits inputs."""
from process_runner import run_process
from pathlib import Path
import argparse,sqlite3,json,subprocess,zipfile,hashlib,shutil,re,copy,sys,struct
from collections import Counter
from string_table_codec import add,hash16
from asset_package import finalize
from worker_process import run as run_python

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build(a):
 out=a.output.resolve();dbpath=a.database.resolve();native=a.donor_zip.resolve();mount=a.mount.resolve()
 if out.exists():raise FileExistsError(out)
 out.mkdir(parents=True);tool=Path(getattr(a,'tool',None) or Path(__file__).parent/'tool/ModelProbe.dll');s=sqlite3.connect('file:'+dbpath.as_posix()+'?mode=ro',uri=True);s.row_factory=sqlite3.Row;donor=dict(s.execute('select * from Data_Car where Id=?',(a.donor_id,)).fetchone());dm=donor['MediaName']
 command=['--database',str(dbpath),'--donor-id',str(a.donor_id),'--media-name',a.media_name,'--output',str(out/'registration')]
 if getattr(a,'car_id',None) is not None:command+=['--car-id',str(a.car_id)]
 run_python('registration',command,check=True,capture_output=True)
 report=json.loads((out/'registration/report.json').read_text());cid=report['new_id'];dest=out/'files/mediapc/cars'/a.media_name.lower();dest.mkdir(parents=True);expected={};tables=[r[0] for r in s.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")];d=sqlite3.connect(out/'registration/gamedbRC.staged.slt');d.row_factory=sqlite3.Row
 def cols(t):return [r[1] for r in d.execute('pragma table_info("'+t+'")')]
 def pk(t):p=[r[1] for r in d.execute('pragma table_info("'+t+'")') if r[5]];return p[0] if len(p)==1 else next((x for x in cols(t) if x.lower()=='id'),None)
 def newid(t,k):return d.execute('select coalesce(max("'+k+'"),0)+1 from "'+t+'"').fetchone()[0]
 def insert(t,r):cc=list(r);d.execute('insert into "'+t+'"('+','.join('"'+x+'"' for x in cc)+') values('+','.join('?' for x in cc)+')',[r[x] for x in cc])
 ownerMaps={};partMaps=report['primary_key_maps']
 for group,owner,root,rootkey in [('CarBody','CarBodyID','Data_CarBody','Id'),('Engine','EngineID','Data_Engine','EngineID'),('Motor','MotorID','Data_Motor','MotorID'),('Drivetrain','DrivetrainID','Data_Drivetrain','DrivetrainID')]:
  rr=[dict(x) for x in s.execute('select * from List_Upgrade'+group+' where Ordinal=?',(a.donor_id,))];mapping={}
  for oldowner in sorted({r[owner] for r in rr}):
   r=dict(s.execute('select * from "'+root+'" where "'+rootkey+'"=?',(oldowner,)).fetchone());n=newid(root,rootkey);r[rootkey]=n;insert(root,r);mapping[oldowner]=n
  ownerMaps[group]=mapping
  for t in tables:
   cc=cols(t);key=next((x for x in cc if x.lower()==owner.lower()),None)
   if key is None or t==root:continue
   for oldowner,newowner in mapping.items():
    if 'Ordinal' in cc:
     # Registration already cloned car-owned rows; only rewrite those, never donor rows.
     d.execute('update "'+t+'" set "'+key+'"=? where Ordinal=? and "'+key+'"=?',(newowner,cid,oldowner));continue
    if not t.startswith('List_Upgrade'):continue
    for r in s.execute('select * from "'+t+'" where "'+key+'"=?',(oldowner,)).fetchall():
     r=dict(r);r[key]=newowner;k=pk(t)
     if k and k!=key:
      oldpart=r[k];r[k]=newid(t,k);partMaps.setdefault(t,{})[str(oldpart)]=r[k]
     insert(t,r)
 # Dedicated stock-rim identity; source IDs never reused globally.
 wheel=dict(s.execute('select * from List_Wheels where ID=?',(donor['StockWheelID'],)).fetchone());wheelid=newid('List_Wheels','ID');wheel.update(ID=wheelid,MediaName=a.media_name,IconPath=a.media_name);insert('List_Wheels',wheel)
 d.execute('update Data_Car set StockWheelID=?,ModelId=?,Thumbnail=replace(Thumbnail,?,?) where Id=?',(wheelid,cid,str(a.donor_id),str(cid),cid));stockanns=s.execute('select * from WheelAnnotations where WheelId=?',(donor['StockWheelID'],)).fetchall()
 for ar in stockanns:
  r=dict(ar);r['WheelId']=wheelid;k=pk('WheelAnnotations')
  if k:r[k]=newid('WheelAnnotations',k)
  insert('WheelAnnotations',r)
 if not stockanns:
  r=dict(s.execute('select * from WheelAnnotations limit 1').fetchone());r['WheelId']=wheelid;r['CategoryId']=1;r['ID']=newid('WheelAnnotations','ID');insert('WheelAnnotations',r)
 # Identity text is explicit: this is a donor-baseline test, not GR GT source physics.
 labels={'IDS_Port_'+a.media_name:a.display_name};locales=[]
 for lang in ['EN','GB']:
  locale=mount/'mediapc/stripped/stringtables'/f'{lang}.zip'
  if not locale.exists():locale=mount/'media/stripped/stringtables'/f'{lang}.zip'
  target=out/'files/mediapc/stripped/stringtables'/f'{lang}.zip';target.parent.mkdir(parents=True,exist_ok=True)
  with zipfile.ZipFile(locale) as z:
   payload,ids=add(z.read('Data_Car.str'),labels)
   with zipfile.ZipFile(target,'w') as oz:
    for info in z.infolist():
     info=copy.copy(info);data=payload if info.filename=='Data_Car.str' else z.read(info.filename);extra=bytearray(info.extra);at=0;offset=oz.fp.tell()+30+len(info.filename.encode('utf8'))+len(extra)
     while at+4<=len(extra):
      tag,size=struct.unpack_from('<HH',extra,at)
      if tag==0x1123:struct.pack_into('<I',extra,at+4,offset)
      at+=4+size
     info.extra=bytes(extra);oz.writestr(info,data)
  name='_&'+str(hash16('Data_Car')<<16|ids[next(iter(labels))]);d.execute('update Data_Car set DisplayName=?,ModelShort=? where Id=?',(name,name,cid));locales.append(str(locale))
 # Safely unpack the complete native asset baseline; retain native binary assets.
 with zipfile.ZipFile(native) as z:
  for e in z.infolist():
   if e.is_dir():continue
   rel=e.filename.replace('\\','/');parts=Path(rel).parts
   if rel.startswith('/') or ':' in rel or '..' in parts:raise ValueError('Unsafe archive entry')
   if rel.lower()==(dm+'.carbin').lower():rel=a.media_name+'.carbin'
   if rel.lower()==('ui/'+dm+'.xaml').lower():rel='UI/'+a.media_name+'.xaml'
   target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True);data=z.read(e)
   if target.suffix.lower() in ['.xml','.xaml']:
    try:data=data.decode('utf-8-sig').replace(dm,a.media_name).encode('utf-8')
    except UnicodeDecodeError:pass
   target.write_bytes(data)
 mapping=dict(donorMedia=dm,newMedia=a.media_name,carId=cid,partIds=partMaps,bodyOwners=ownerMaps['CarBody'])
 if a.source_zip:
  part=a.part or 'Scene/Exterior/Hood/hood_a.modelbin';run_process(['dotnet',str(tool),'--part-probe',str(a.source_zip.resolve()),str(native),part,str(out/'source-piece')],check=True)
  model=out/'source-piece'/Path(part.replace('\\','/')).name;run_process(['dotnet',str(tool),'--verify-part-geometry',str(a.source_zip.resolve()),part,str(model),str(out/'source-piece/geometry.json')],check=True)
  rel='source_probe/'+model.name;target=dest/rel;target.parent.mkdir(exist_ok=True);shutil.copy2(model,target);mapping.update(hoodPath='game:\\media\\cars\\'+a.media_name.lower()+'\\'+rel.replace('/','\\'),hoodModel=str(target.resolve()))
 mapfile=out/'scene-map.json';mapfile.write_text(json.dumps(mapping,indent=2));carbin=dest/(a.media_name+'.carbin');run_process(['dotnet',str(tool),'--clone-native-scene',str(carbin),str(mapfile),str(out/'scene-rebuilt.carbin')],check=True);shutil.copy2(out/'scene-rebuilt.carbin',carbin)
 # Native stock-wheel picker expects paths at the unprefixed car root, as well as its library archive.
 from source_wheels import entries as wheel_entries,select as select_wheel
 candidates=wheel_entries([p.relative_to(dest).as_posix() for p in dest.rglob('*.modelbin')])
 nativewheel=dest/select_wheel(candidates,'LF') if candidates else None
 if nativewheel:
  for suffix in ['wheelLF','wheel_LF']:
   target=dest/'scene/_library/scene/wheels'/(a.media_name+'_'+suffix+'.modelbin');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(nativewheel,target)
 # Canonical rig aliases are based on file roles, not the donor media prefix.
 for ending in ('_skeleton.modelbin','_skeleton.gr2'):
  rigs=list((dest/'scene').glob('*'+ending))
  if len(rigs)!=1:raise ValueError('Unique native rig file required: '+ending)
  for prefix in (a.media_name,dm):
   target=dest/'scene'/(prefix+ending)
   if not target.exists():shutil.copy2(rigs[0],target)
 run_process(['dotnet',str(tool),'--rebase-native-assets',str(dest),dm,a.media_name,str(out/'asset-rebase.json')],check=True)
 run_process(['dotnet',str(tool),'--verify-native-assets',str(native),str(dest),str(out/'native-geometry.json')],check=True)
 (out/'asset-package.json').write_text(json.dumps(finalize(out/'files',a.media_name,dm),indent=2))
 # Native donor images may live in a DLC bucket rather than RC0.
 from thumbnail_adapter import copy_native
 thumbs=copy_native(mount,donor['Thumbnail'],a.donor_id,cid,out/'files')
 if thumbs['files']:d.execute('update Data_Car set Thumbnail=? where Id=?',(thumbs['reference'],cid))
 d.commit();assert d.execute('pragma integrity_check').fetchone()[0]=='ok'
 # Every original row remains byte-semantically present; all changes are additive.
 for t in tables:
  before=Counter(tuple(r) for r in s.execute('select * from "'+t+'"'));after=Counter(tuple(r) for r in d.execute('select * from "'+t+'"'));assert not(before-after),t
 d.close();s.close();target=out/'files/mediapc/stripped/gamedbRC.slt';target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(out/'registration/gamedbRC.staged.slt',target)
 dependencies=[dbpath,native]+[Path(x) for x in locales]+thumbs['dependencies'];dependencyFiles=[dict(path=p.relative_to(mount).as_posix(),sha256=sha(p)) for p in dependencies];metadata=dict(baselineDatabasePath=dbpath.relative_to(mount).as_posix(),dependencyFiles=dependencyFiles,version='0.6.0',status='STAGED_NATIVE_CLONE_RUNTIME_UNPROVEN',donorId=a.donor_id,donorMedia=dm,newCarId=cid,newMedia=a.media_name,displayName=a.display_name,stockWheelId=wheelid,owners=ownerMaps,baselineDatabaseSHA256=sha(dbpath),nativeArchiveSHA256=sha(native),sourceProbe=str(a.source_zip) if a.source_zip else None,limitations=['Donor physics/audio/interior/cameras retained','Only one rigid source hood if requested; not a complete source car','Global native calibration/library assets shared read-only','Runtime ID capacity beyond tested IDs not established','No save changes, installation or launch during build'])
 (out/'package.json').write_text(json.dumps(metadata,indent=2));rows=[]
 for file in (out/'files').rglob('*'):
  if file.is_file():rows.append(dict(path=file.relative_to(out/'files').as_posix(),sha256=sha(file),size=file.stat().st_size))
 (out/'payload.json').write_text(json.dumps(rows,indent=2));print(json.dumps(metadata,indent=2));return metadata
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for arg in ['database','mount','donor-zip','output']:p.add_argument('--'+arg,type=Path,required=True)
 p.add_argument('--car-id',type=int)
 p.add_argument('--tool',type=Path)
 p.add_argument('--donor-id',type=int,required=True);p.add_argument('--media-name',required=True);p.add_argument('--display-name',required=True);p.add_argument('--source-zip',type=Path);p.add_argument('--part');build(p.parse_args())
