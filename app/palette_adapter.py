"""Explicit native finish recipes plus source palette order, RGB and own-car DB rows."""
from process_runner import run_process
from pathlib import Path
import subprocess,json,sqlite3,shutil,math

def automatic_recipe(rgb,db):
 if len(rgb)!=3 or not all(math.isfinite(v) and 0<=v<=1 for v in rgb):raise ValueError('Invalid palette preview')
 candidates=db.execute('select distinct ColorClassId,RGB from Combo_Colors where ColorClassId is not null and RGB is not null').fetchall()
 if not candidates:raise ValueError('Native colour-class preview catalogue missing')
 point=[v*255 for v in rgb]
 def distance(row):
  packed=int(row[1]);native=[(packed>>16)&255,(packed>>8)&255,packed&255]
  return (sum((a-b)**2 for a,b in zip(point,native)),int(row[0]),packed)
 chosen=min(candidates,key=distance)
 return dict(nativeRecipe='carcolors/arcticwhite.materialbin',colorClassId=int(chosen[0]),metallic=False)

def stage_palette(source_zip,native_zip,source_materials,native_materials,recipes,own,output,tool,db,car_id,media,primary_mask=None):
 output=Path(output);output.mkdir(parents=True,exist_ok=False);own=Path(own)
 inspect=output/'source-palette.json'
 run_process(['dotnet',str(tool),'--manufacturer-colors',str(source_zip),str(inspect)],check=True,capture_output=True)
 groups=json.loads(inspect.read_text())['Groups'];settings=[];native_recipes={}
 for group in groups:
  primaries=[r for r in group['Entries'] if 'Body' in r['MaterialNames']]
  if len(primaries)!=1:raise ValueError('Explicit primary paint group mapping required')
  primary=primaries[0];key=primary['Path'].replace('\\','/').split('/')[-1]
  rgb=[float(primary['PreviewColor'][k]) for k in ('X','Y','Z')]
  if recipes is None:mapping=automatic_recipe(rgb,db)
  else:
   if key not in recipes:raise ValueError('Missing native finish recipe: '+key)
   mapping=recipes[key]
  if set(mapping)!={'nativeRecipe','colorClassId','metallic'} or not isinstance(mapping['metallic'],bool):raise ValueError('Recipe requires explicit finish, native colour class and metallic flag')
  class_id=int(mapping['colorClassId'])
  if not db.execute('select 1 from Combo_Colors where ColorClassId=? limit 1',(class_id,)).fetchone():raise ValueError('Native colour class absent')
  if not all(math.isfinite(v) and 0<=v<=1 for v in rgb):raise ValueError('Invalid palette preview')
  settings.append((mapping,rgb));native_recipes[key]=mapping['nativeRecipe']
 if not settings:raise ValueError('Empty source palette')
 old=[dict(zip([r[1] for r in db.execute('pragma table_info(Combo_Colors)')],tuple(x))) for x in db.execute('select * from Combo_Colors where Ordinal=? order by Sequence',(car_id,))]
 if not old:raise ValueError('Native primary colour row template absent')
 if db.execute('select 1 from Combo_Colors_Exceptions where Ordinal=?',(car_id,)).fetchone():raise ValueError('Colour exceptions require dedicated mapping')
 plan=dict(sourceCar=str(Path(source_zip).resolve()),nativeCar=str(Path(native_zip).resolve()),sourceMaterials=str(Path(source_materials).resolve()),nativeMaterials=str(Path(native_materials).resolve()),media=media,output=str((output/'assets').resolve()),recipes=native_recipes)
 if primary_mask is not None:
  if primary_mask!=1:raise ValueError('Only source-shell primary mask 1 is verified')
  plan['primaryMaterialMask']=primary_mask
 (output/'plan.json').write_text(json.dumps(plan,indent=2));run_process(['dotnet',str(tool),'--manufacturer-palette-pass',str(output/'plan.json')],check=True,capture_output=True)
 assets=output/'assets'
 for p in assets.rglob('*'):
  if p.is_file() and p.name!='palette-report.json':
   rel=p.relative_to(assets)
   if rel.as_posix()!='ManufacturerColors.bin' and not (rel.parts[0]=='manufacturer_colors' and p.suffix=='.materialbin'):raise ValueError('Unexpected palette payload')
   dest=own/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
 nextid=db.execute('select max(Id)+1 from Combo_Colors').fetchone()[0]
 db.execute('delete from Combo_Colors where Ordinal=?',(car_id,))
 for i,(mapping,rgb) in enumerate(settings):
  r=dict(old[min(i,len(old)-1)])
  if i>=len(old):r['ID']=nextid;nextid+=1
  values=[round(v*255) for v in rgb];r.update(Sequence=i+1,RGB=values[0]<<16|values[1]<<8|values[2],ColorClassId=int(mapping['colorClassId']),Metallic=int(mapping['metallic']))
  db.execute('insert into Combo_Colors('+','.join(r)+') values('+','.join('?' for _ in r)+')',list(r.values()))
 return json.loads((assets/'palette-report.json').read_text())|dict(databasePaletteCount=len(settings),status='ADAPTED_RUNTIME_UNVERIFIED')

