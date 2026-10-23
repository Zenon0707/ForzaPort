"""Automatic FH6 conversion passes; explicit approximations and runtime-unproven coverage."""
from process_runner import run_process
from pathlib import Path
import argparse,zipfile,json,sqlite3,subprocess,sys,hashlib
import shutil
from contextlib import closing
from universal_port import plan
from audio_adapter import choose_sound
from import_registry import assert_new_source
from worker_process import run as run_python

VERSION='0.10.16.5-experimental'

def choose_donor(source,target,car,override=None,archives=None,source_zip=None):
 from donor_selection import choose
 return choose(source,target,car,archives,source_zip,override)

def build(a):
 from conversion_pipeline import configure
 configure(a)
 if getattr(a,'experimental_steering',False) and not getattr(a,'auto_upgrades',False):raise ValueError('Experimental steering requires automatic upgrade calibration')
 tool=Path(getattr(a,"tool",None) or Path(__file__).parent/"tool/ModelProbe.dll").resolve()
 if not tool.is_file():raise FileNotFoundError("Built ModelProbe tool missing; supply --tool or build the application bundle")
 from resource_preflight import check as check_resources
 resources=check_resources(tool,getattr(a,'texture_runtime',None),getattr(a,'source_cabin',False))
 if getattr(a,"auto_visual_upgrades",False) and not a.rigid_shell:raise ValueError("auto-visual-upgrades requires a converted source rigid-shell")
 if getattr(a,'thumbnail_hires_archive',None) and not getattr(a,'thumbnail_archive',None):raise ValueError('thumbnail-hires-archive requires thumbnail-archive')
 if a.source_cabin and not a.rigid_shell:raise ValueError('source-cabin requires rigid-shell')
 explicit_palette=bool(getattr(a,'adapter_plan',None) and 'palette' in json.loads(a.adapter_plan.read_text()))
 factory=a.rigid_shell and not getattr(a,'skip_factory_paints',False) and not explicit_palette
 if factory and not getattr(a,'source_materials',None):raise ValueError('Full source conversion requires source-materials for factory paints, an explicit palette adapter plan, or skip-factory-paints')
 if a.rigid_shell and a.baseline_only:raise ValueError('rigid-shell and baseline-only are mutually exclusive')
 root=a.test_root.resolve();mount=root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount';db=mount/'mediapc/stripped/gamedbRC.slt';out=a.output.resolve()
 if not db.is_file():db=mount/'media/stripped/gamedbRC.slt'
 if out.exists():raise FileExistsError('Use a fresh output directory')
 with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as target:
  source.row_factory=sqlite3.Row;car=source.execute('select * from Data_Car where lower(MediaName)=lower(?)',(a.source_zip.stem,)).fetchall()
  if len(car)!=1:raise ValueError('Archive basename must identify exactly one source Data_Car.MediaName')
  car=dict(car[0]);assert_new_source(root,target,car['MediaName'],a.allow_duplicate_prototype);donor_override=a.donor_id
  with closing(sqlite3.connect((mount/'media/stripped/gamedbRC.slt').as_uri()+'?mode=ro',uri=True)) as native_catalog:
   donor=choose_donor(source,native_catalog,car,donor_override,mount/'media/cars',a.source_zip)
 profile=plan(a.source_database,db,a.source_zip);profile['resources']=resources;native=mount/'media/cars'/(donor['media']+'.zip')
 from instrument_mapping import stage as instrument_stage
 # Declaration analysis only; telemetry/curve compatibility is not inferred.
 # Saved after the build output is created below.
 from source_presentation import resolve as resolve_presentation
 with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source:
  presentation=resolve_presentation(source,car,a.source_zip,getattr(a,'source_materials',None),a.name)
 a.name=presentation['name'];profile['sourcePresentation']=presentation
 if not getattr(a,'thumbnail_archive',None) and presentation['thumbnails'].get('RC0'):
  a.thumbnail_archive=Path(presentation['thumbnails']['RC0'])
  if presentation['thumbnails'].get('RC0HiRes'):a.thumbnail_hires_archive=Path(presentation['thumbnails']['RC0HiRes'])
 with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect((mount/'media/stripped/gamedbRC.slt').as_uri()+'?mode=ro',uri=True)) as target:
  source.row_factory=target.row_factory=sqlite3.Row;audio=[]
  for eid in profile['owners']['Engine']:
   engine=dict(source.execute('select * from Data_Engine where EngineID=?',(eid,)).fetchone())
   try:audio.append(choose_sound(engine,target))
   except NotImplementedError as e:audio.append(dict(sourceEngine=eid,status='UNSUPPORTED',reason=str(e)))
  profile['audioApproximations']=audio
 if getattr(a,'electric_stock',False) and not donor['electric']:raise ValueError('electric-stock requires an electric source and donor')
 if not native.is_file():raise FileNotFoundError('Native donor archive missing: '+str(native))
 part=a.part or profile['parts']['recommendedFirstPiece'];out.mkdir(parents=True);package=out/'package'
 command=['--tool',str(tool),'--database',str(db),'--mount',str(mount),'--donor-zip',str(native),'--donor-id',str(donor['id']),'--media-name',a.media_name,'--display-name',a.name or (car['MediaName']+' [donor prototype]'),'--output',str(package)]
 if getattr(a,'car_id',None) is not None:command+=['--car-id',str(a.car_id)]
 if part and not a.baseline_only:command+=['--source-zip',str(a.source_zip.resolve()),'--part',part]
 run_python('native_clone',command,check=True)
 staged=package/'files/mediapc/stripped/gamedbRC.slt';meta=json.loads((package/'package.json').read_text());meta['sourcePresentation']=presentation
 profile['instruments']=instrument_stage(a.source_zip,native,out/'instruments');meta['instruments']=profile['instruments']
 if a.rigid_shell or getattr(a,'auto_stock',False) or getattr(a,'auto_lights',False) or getattr(a,'auto_audio',False) or getattr(a,'auto_upgrades',False) or getattr(a,'auto_visual_upgrades',False) or getattr(a,'auto_livery',False) or getattr(a,'thumbnail_archive',None):
  meta['automaticBuildState']='INCOMPLETE';(package/'package.json').write_text(json.dumps(meta,indent=2))
 if a.rigid_shell:
  if a.baseline_only:raise ValueError('rigid-shell and baseline-only are mutually exclusive')
  batch=out/'rigid-parts'
  run_python('forza_port',['--tool',str(tool),'--database',str(db),'--donor-id',str(donor['id']),'--media-name',a.media_name[:48]+'_Audit','--source-zip',str(a.source_zip.resolve()),'--donor-zip',str(native),'--output',str(batch),'--all-parts','--max-parts','512','--no-output-zip'],check=False)
  manifest=batch/'manifest.json'
  if not manifest.is_file():raise RuntimeError('Rigid inventory failed before producing a manifest')
  own=package/'files/mediapc/cars'/a.media_name.lower();shell=out/'rigid-shell'
  run_process(['dotnet',str(tool),'--stage-rigid-assembly' if a.source_cabin else '--stage-rigid-shell',str(own/(a.media_name+'.carbin')),str(a.source_zip.resolve()),str(manifest),str(shell)],check=True)
  shutil.copytree(shell/'source_shell',own/'source_shell');shutil.copy2(shell/(a.media_name+'.carbin'),own/(a.media_name+'.carbin'))
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media'])
  meta['limitations']=[x for x in meta['limitations'] if not x.startswith('Only one rigid source hood')]
  meta['limitations']+=['EXPERIMENTAL static source exterior and optional rigid cabin; native running gear retained; animation and lamps not fully integrated; unverified parts withheld']
  profile['rigidShell']=json.loads((shell/'shell-report.json').read_text())
 with closing(sqlite3.connect(staged)) as c,c:
  c.execute('update Data_Car set Year=?,BaseCost=? where Id=?',(car['Year'],car['BaseCost'],meta['newCarId']))
  assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
 profile.update(status='DONOR_TEST_VEHICLE_RUNTIME_UNPROVEN',version=VERSION,baseline=donor,sourceIdentity=dict(mediaName=car['MediaName'],year=car['Year'],price=car['BaseCost']),sourcePart=part if part and not a.baseline_only else None)
 from manufacturer_adapter import stage as manufacturer_stage
 with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(staged)) as target,target:
  profile['brand']=manufacturer_stage(source,target,car,meta['newCarId'],a.media_name,package/'files',mount,a.source_materials.resolve().parents[2] if a.source_materials else None,tool,a.texture_runtime,out/'manufacturer',source_locale=presentation.get('locale'))
 meta['manufacturerTranslation']=profile['brand']
 (out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if a.rigid_shell and not getattr(a,'auto_stock',False):
  from geometry_adapter import adapt_car as geometry_stock
  with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(staged)) as target,target:
   profile['requiredGeometry']=geometry_stock(source,target,car['Id'],meta['newCarId'])
  meta['requiredGeometry']=profile['requiredGeometry']
  (out/'source-geometry-report.json').write_text(json.dumps(profile['requiredGeometry'],indent=2));(out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if getattr(a,'electric_stock',False) and not getattr(a,'auto_stock',False):
  from electric_adapter import stage as stage_electric
  motor_db=out/'electric-stock.slt'
  profile['electricStock']=stage_electric(a.source_database,staged,car['Id'],meta['newCarId'],motor_db)
  __import__('os').replace(motor_db,staged)
  (out/'electric-stock-report.json').write_text(json.dumps(profile['electricStock'],indent=2))
  meta['electricStock']=profile['electricStock']
  meta['limitations']=[x for x in meta['limitations'] if x!='Donor physics/audio/interior/cameras retained']+profile['electricStock']['limitations']
  (out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if getattr(a,'auto_stock',False):
  from stock_adapter import stage as stage_stock
  stock_db=out/'source-stock.slt'
  profile['automaticStock']=stage_stock(a.source_database,staged,car['Id'],meta['newCarId'],stock_db)
  __import__('os').replace(stock_db,staged)
  meta['automaticStock']=profile['automaticStock'];meta['limitations']+=profile['automaticStock']['limits']
  if a.rigid_shell and 'mass' not in profile['automaticStock']['geometry']:raise ValueError('Complete source-shell conversion requires physics mass/centre of mass')
  (out/'source-stock-report.json').write_text(json.dumps(profile['automaticStock'],indent=2))
  (out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if getattr(a,'auto_lights',False):
  from lighting_adapter import match_or_retain_native
  with zipfile.ZipFile(a.source_zip) as z:source_lights=z.read('LightPresets.bin')
  own_lights=package/'files/mediapc/cars'/a.media_name.lower()/'LightPresets.bin'
  matched,light_report=match_or_retain_native(source_lights,own_lights.read_bytes());own_lights.write_bytes(matched)
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media'])
  meta['projectorColour']=light_report;profile['projectorColour']=light_report
  (out/'projector-report.json').write_text(json.dumps(light_report,indent=2));(out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if getattr(a,'auto_audio',False):
  from stock_audio import adapt as audio_stock
  with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect((mount/'media/stripped/gamedbRC.slt').resolve().as_uri()+'?mode=ro',uri=True)) as native_db,closing(sqlite3.connect(staged)) as target,target:
   profile['stockAudio']=audio_stock(source,native_db,target,car['Id'],meta['newCarId'],mount)
  meta['stockAudio']=profile['stockAudio'];meta['dependencyFiles'].append(dict(path=profile['stockAudio']['bank'],sha256=profile['stockAudio']['bankSHA256']))
  (out/'stock-audio-report.json').write_text(json.dumps(profile['stockAudio'],indent=2));(out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if a.rigid_shell or getattr(a,'auto_stock',False) or getattr(a,'auto_audio',False):
  meta['limitations']=[v for v in meta['limitations'] if v!='Donor physics/audio/interior/cameras retained']
  meta['limitations'].append('Native camera/collision/animation rig retained; only explicitly requested source models, stock calibration and audio policies adapted.')
 if getattr(a,'auto_upgrades',False):
  from upgrade_adapter import adapt as upgrades
  with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(staged)) as target,target:
   experimental=bool(getattr(a,'experimental_steering',False));suspension_parts={};extra=[]
   if experimental:
    from experimental_steering import add_drift
    suspension_parts,extra=add_drift(source,target,car['Id'],meta['newCarId'])
   profile['upgradeCalibration']=upgrades(source,target,car['Id'],meta['newCarId'],suspension_parts)
   if experimental:
    from experimental_steering import contract,publish,sidecar
    report=contract(source,target,car['Id'],meta['newCarId'],profile['upgradeCalibration'],extra)
    publish(package/'files/mediapc/cars'/a.media_name.lower(),report)
    sidecar(package/'files',a.media_name,report)
    profile['experimentalSteering']=meta['experimentalSteering']=report
    (out/'experimental-steering-report.json').write_text(json.dumps(report,indent=2))
    for choice in extra:
     if choice['status']=='EXPERIMENTAL_DRIFT_CHOICE':print('Experimental source drift suspension: additional Race suspension, price '+str(choice['price'])+'. Steering limits require the experimental runtime; rear steering is not implemented.')
  meta['upgradeCalibration']=profile['upgradeCalibration'];meta['limitations']+=profile['upgradeCalibration']['limits']
  (out/'upgrade-report.json').write_text(json.dumps(profile['upgradeCalibration'],indent=2));(out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if getattr(a,'auto_visual_upgrades',False):
  from automatic_visual_upgrades import stage as stage_visuals
  profile['sourceVisualUpgrades']=stage_visuals(a.source_database,a.source_zip,staged,car['Id'],meta['newCarId'],package/'files/mediapc/cars'/a.media_name.lower(),native,tool,out/'source-visual-upgrades')
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media'])
  meta['sourceVisualUpgrades']=profile['sourceVisualUpgrades']
 if getattr(a,'thumbnail_archive',None):
  if not a.texture_runtime:raise ValueError('Source thumbnails require texture-runtime')
  from thumbnail_adapter import source_image
  template=package/'files/mediapc/stripped/RC0'/('Thumbnail_'+str(meta['newCarId'])+'_Big.swatchbin')
  if not template.is_file():raise ValueError('Native thumbnail template missing')
  template_zip=out/'native-thumbnail-template.zip'
  with zipfile.ZipFile(template_zip,'w') as z:z.write(template,'template.swatchbin')
  profile['sourceThumbnails']=[]
  for bucket_name,archive in [('RC0',a.thumbnail_archive),('RC0HiRes',a.thumbnail_hires_archive or a.thumbnail_archive)]:
   profile['sourceThumbnails'].append(source_image(template_zip,'template.swatchbin',archive,car['Id'],meta['newCarId'],package/'files',out/('thumbnail-'+bucket_name),tool,a.texture_runtime,bucket_name))
  meta['sourceThumbnails']=profile['sourceThumbnails'];(out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if factory:
  from factory_paints import stage as factory_stage
  with closing(sqlite3.connect(staged)) as target,target:
   profile['factoryPaints']=factory_stage(a.source_zip,native,a.source_materials,mount/'media/cars/_library/Materials.zip',package/'files/mediapc/cars'/a.media_name.lower(),out/'factory-paints',tool,target,meta['newCarId'],a.media_name)
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media']);meta['factoryPaints']=profile['factoryPaints']
  (out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 if getattr(a,'auto_livery',False):
  if not a.texture_runtime:raise ValueError('auto-livery requires texture-runtime')
  from livery_adapter import stage as stage_livery
  profile['automaticLivery']=stage_livery(a.source_zip,native,package/'files/mediapc/cars'/a.media_name.lower(),out/'auto-livery',tool,a.texture_runtime)
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media'])
 if getattr(a,'source_cabin',False):
  from source_wheels import stage as convert_source_wheels
  profile['stockWheels']=convert_source_wheels(a.source_zip,native,package/'files/mediapc/cars'/a.media_name.lower(),out/'source-wheels',tool)
  meta['stockWheels']=profile['stockWheels']
  from cabin_locators import stage as locator_stage
  locator_own=package/'files/mediapc/cars'/a.media_name.lower()
  locator_out=out/'cabin-locators'
  profile['cabinLocators']=locator_stage(a.source_zip,locator_own,locator_out)
  if (locator_out/'Locators.xml').is_file():shutil.copy2(locator_out/'Locators.xml',locator_own/'Locators.xml')
  meta['cabinLocators']=profile['cabinLocators']
  from steering_animation_adapter import stage as steering_stage
  profile['steeringAnimation']=steering_stage(a.source_zip,native,package/'files/mediapc/cars'/a.media_name.lower(),out/'steering-animation',tool)
  meta['steeringAnimation']=profile['steeringAnimation']
  from cockpit_adapter import stage as cockpit_stage
  finish=out/'cabin-finishes';own=package/'files/mediapc/cars'/a.media_name.lower()
  run_process(['dotnet',str(tool),'--finish-tint',str(a.source_zip),str(native),str(own),str(finish)],check=True,capture_output=True)
  profile['cabinFinishes']=json.loads((finish/'finish-report.json').read_text(encoding='utf-8'))
  for path in finish.rglob('*.modelbin'):
   target=own/path.relative_to(finish);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
  profile['cockpitDetail']=cockpit_stage(package/'files/mediapc/cars'/a.media_name.lower(),out/'cockpit-detail',tool)
  from driver_alignment import stage as driver_stage
  profile['driverAlignment']=driver_stage(a.source_zip,native,own,out/'driver-alignment',tool)
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media']);meta['cockpitDetail']=profile['cockpitDetail'];meta['cabinFinishes']=profile['cabinFinishes']
  (out/'port-plan.json').write_text(json.dumps(profile,indent=2),encoding='utf-8')
 from vehicle_category import adapt as adapt_category
 from conversion_contracts import driver_report
 source_locale=getattr(a,'source_category_locale',None) or presentation.get('locale')
 if source_locale is None and getattr(a,'source_materials',None):
  source_locale=a.source_materials.resolve().parents[2]/'stripped/stringtables/EN.zip'
 with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(staged)) as target,target:
  profile['categoryTranslation']=adapt_category(source,target,car['Id'],meta['newCarId'],source_locale,mount/'media/stripped/stringtables/EN.zip')
 meta['categoryTranslation']=profile['categoryTranslation']
 from pi_diagnostics import diagnose as diagnose_pi
 with closing(sqlite3.connect(a.source_database.resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(staged)) as target:
  profile['piTranslation']=diagnose_pi(source,target,car['Id'],meta['newCarId'])
 meta['piTranslation']=profile['piTranslation']
 (out/'pi-report.json').write_text(json.dumps(profile['piTranslation'],indent=2))
 (out/'category-report.json').write_text(json.dumps(profile['categoryTranslation'],indent=2),encoding='utf-8')
 meta['driverPlacement']=driver_report(package/'files/mediapc/cars'/a.media_name.lower(),native,profile.get('cabinLocators',{}),profile.get('driverAlignment'))
 profile['driverPlacement']=meta['driverPlacement'];meta['conversionContractVersion']=1
 (out/'driver-placement-report.json').write_text(json.dumps(meta['driverPlacement'],indent=2),encoding='utf-8')
 (out/'port-plan.json').write_text(json.dumps(profile,indent=2),encoding='utf-8')
 if a.rigid_shell:
  from surface_mapping import stage as stage_surfaces
  profile['surfaceMapping']=stage_surfaces(a.source_zip,package/'files/mediapc/cars'/a.media_name.lower(),out/'surface-mapping',tool)
  meta['surfaceMapping']=profile['surfaceMapping']
  from ambient_occlusion import stage as stage_ao
  profile['ambientOcclusion']=stage_ao(a.source_zip,package/'files/mediapc/cars'/a.media_name.lower(),out/'ambient-occlusion',tool,a.texture_runtime)
  meta['ambientOcclusion']=profile['ambientOcclusion']
  if a.source_cabin:
   from analog_gauges import stage as stage_gauges
   profile['analogGauges']=stage_gauges(a.source_zip,native,package/'files/mediapc/cars'/a.media_name.lower(),out/'analog-gauges',tool);meta['analogGauges']=profile['analogGauges']
   profile['digitalGauges']=stage_gauges(a.source_zip,native,package/'files/mediapc/cars'/a.media_name.lower(),out/'digital-gauges',tool,command='--stage-digital-gauges');meta['digitalGauges']=profile['digitalGauges']
  (out/'port-plan.json').write_text(json.dumps(profile,indent=2),encoding='utf-8')
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media'])
 if a.rigid_shell and getattr(a,'auto_lights',False):
  own=package/'files/mediapc/cars'/a.media_name.lower();lamp_output=out/'lamp-materials'
  run_process(['dotnet',str(tool),'--stage-automatic-lamps',str(a.source_zip),str(native),str(own),str(lamp_output)],check=True)
  profile['lampMaterials']=json.loads((lamp_output/'report.json').read_text());meta['lampMaterials']=profile['lampMaterials']
  for path in lamp_output.rglob('*.modelbin'):
   target=own/path.relative_to(lamp_output);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
  from asset_package import finalize
  finalize(package/'files',a.media_name,donor['media'])
 if 'automaticBuildState' in meta:meta['automaticBuildState']='COMPLETE'
 meta.update(version=VERSION,sourceCar=profile['sourceIdentity'],baseline=donor,status='DONOR_TEST_VEHICLE_RUNTIME_UNPROVEN');(package/'package.json').write_text(json.dumps(meta,indent=2))
 rows=[]
 for p in sorted((package/'files').rglob('*')):
  if p.is_file():rows.append(dict(path=p.relative_to(package/'files').as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size))
 (package/'payload.json').write_text(json.dumps(rows,indent=2))
 if getattr(a,'adapter_plan',None):
  from integrate_car import apply
  profile['adapters']=apply(package,a.source_database,a.source_zip,json.loads(a.adapter_plan.read_text()),out/'adapters',tool,getattr(a,'texture_runtime',None))
  (out/'port-plan.json').write_text(json.dumps(profile,indent=2))
 from conversion_pipeline import coverage
 meta=json.loads((package/'package.json').read_text())
 meta['conversionCoverage']=coverage(profile,meta)
 (package/'package.json').write_text(json.dumps(meta,indent=2))
 (out/'conversion-coverage.json').write_text(json.dumps(meta['conversionCoverage'],indent=2))
 from package_validation import validate
 validate(package)
 from registration_delta import seal
 seal(package,db,mount)
 run_python('install_package',['verify','--package',str(package),'--test-root',str(root),'--tool',str(tool)],check=True)
 print(json.dumps(dict(version=VERSION,package=str(package),baseline=donor,sourcePart=profile['sourcePart'],status='READY_FOR_EXPLICIT_TEST_INSTALL_RUNTIME_UNPROVEN',limitations=meta['limitations']+['Nothing installed or launched by build']),indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',action='version',version=VERSION)
 for n in ['source-database','source-zip','test-root','output']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--car-id',type=int,help='Reserved queue car ID; registration rejects collisions')
 p.add_argument('--tool',type=Path,help='Built ModelProbe DLL; packaged applications use their bundled tool')
 p.add_argument('--source-category-locale',type=Path,help='Optional English source category strings ZIP; otherwise derived from source materials location')
 p.add_argument('--all-supported',action='store_true',help='Run supported shell/cabin, stock power/geometry/PI, lights, audio, mechanical upgrades, factory paints and vinyl adapters together; remaining gaps reported explicitly')
 p.add_argument('--auto-visual-upgrades',action='store_true',help='Convert supported source front aero/rear wing geometry, database dependencies and conditional scene branches; withhold unsupported donor choices')
 p.add_argument('--auto-livery',action='store_true',help='Stage supported source vinyl masks and projector layout; reject unknown atlas layouts')
 p.add_argument('--source-materials',type=Path,help='Source materials archive for required full-shell factory palettes')
 p.add_argument('--skip-factory-paints',action='store_true',help='Explicitly retain donor palettes for a diagnostic conversion')
 p.add_argument('--adapter-plan',type=Path,help='Explicit palette/livery/tyre/steering integration policies; no runtime hook installation')
 p.add_argument('--texture-runtime',type=Path,help='Native texture runtime for normalized livery staging')
 p.add_argument('--thumbnail-archive',type=Path,help='Optional source RC0 image archive; exact tiled source thumbnail conversion requires texture-runtime')
 p.add_argument('--thumbnail-hires-archive',type=Path,help='Optional source RC0HiRes archive; falls back to source RC0')
 p.add_argument('--auto-upgrades',action='store_true',help='Adapt representable existing mechanical/tyre choices, preserving installed IDs; missing source tiers reported')
 p.add_argument('--experimental-steering',action='store_true',help='Opt-in source drift choice and steering-limit maps; requires experimental runtime, no rear-steer emulation')
 p.add_argument('--auto-audio',action='store_true',help='Apply a native bank-backed stock engine sound approximation; EV native motor sound retained')
 p.add_argument('--auto-lights',action='store_true',help='Automatically match source projected-beam RGB onto the native profile; rejects unknown/ambiguous layouts')
 p.add_argument('--auto-stock',action='store_true',help='Automatically choose a compatible native powertrain donor and stage supported source stock geometry, power and gears; fails on unsupported topology')
 p.add_argument('--electric-stock',action='store_true',help='Experimental isolated source EV motor/curve and stock transmission values; native AWD/differential fidelity unproven')
 p.add_argument('--source-cabin',action='store_true',help='Experimental nonanimated source rigid cabin instead of donor interior')
 p.add_argument('--media-name',required=True);p.add_argument('--name');p.add_argument('--donor-id',type=int);p.add_argument('--part');p.add_argument('--baseline-only',action='store_true',help='Keep all donor visuals; skip the source hood probe');p.add_argument('--rigid-shell',action='store_true',help='Experimental source stock exterior; retains donor running gear/interior and withholds unverified parts');p.add_argument('--allow-duplicate-prototype',action='store_true',help='Explicitly opt into another experimental identity for an installed source car')
 build(p.parse_args())
