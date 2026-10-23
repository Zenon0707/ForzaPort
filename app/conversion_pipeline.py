"""One supported-build recipe and explicit per-feature evidence; never implies runtime parity."""
FEATURES=('registration','name','autoshow','category','geometry','wheels','materials','interior','powertrain','handling','pi','driver','mirrors','lights','mechanicalUpgrades','visualUpgrades','factoryColours','vinylMasks','dirtMapping','thumbnails','audio','animations','displays')

def configure(args):
    if not getattr(args,'all_supported',False):return args
    if getattr(args,'baseline_only',False):raise ValueError('all-supported conflicts with baseline-only')
    for key in ('name','source_materials','texture_runtime'):
        if not getattr(args,key,None):raise ValueError('all-supported requires '+key.replace('_','-'))
    if getattr(args,'skip_factory_paints',False):raise ValueError('all-supported cannot skip factory paints')
    for key in ('rigid_shell','source_cabin','auto_stock','auto_lights','auto_audio','auto_upgrades','auto_livery','auto_visual_upgrades'):setattr(args,key,True)
    return args

def coverage(profile,meta):
    report={name:dict(status='UNIMPLEMENTED',evidence=None)for name in FEATURES}
    def mark(name,evidence,status='STAGED_RUNTIME_UNPROVEN'):report[name]=dict(status=status,evidence=evidence)
    mark('registration',dict(carId=meta['newCarId'],media=meta['newMedia']))
    mark('name','Native string-table registration; explicit display-name input')
    if profile.get('sourcePresentation'):mark('name',profile['sourcePresentation'],'APPROXIMATION' if profile['sourcePresentation']['nameOrigin']=='ARCHIVE_FALLBACK' else 'STAGED_RUNTIME_UNPROVEN')
    mark('wheels','Native donor rims retained by the generic build; source rim conversion is not yet automatic','PARTIAL')
    if profile.get('stockWheels',{}).get('status')=='VERIFIED_SOURCE_WHEEL_REUSED_RUNTIME_UNPROVEN':
        mark('wheels','Hash-pinned previously verified source rims reused; used-bone transforms checked, geometry unchanged; gameplay regression test still required','STAGED_RUNTIME_UNPROVEN')
    if profile.get('stockWheels',{}).get('status')=='SOURCE_STOCK_WHEEL_CONVERTED_RUNTIME_UNPROVEN':
        mark('wheels',dict(strategy='Dynamic source stock conversion; no private recipes',unboundSourceVariants=profile['stockWheels'].get('unboundSourceVariants',[]),limits='Native finish approximation; motion/morph gameplay unproven'),'PARTIAL' if profile['stockWheels'].get('unboundSourceVariants') else 'STAGED_RUNTIME_UNPROVEN')
    mark('thumbnails','Source thumbnail archive absent; donor image retained. This is not source model fidelity.','DONOR_RETAINED')
    mark('autoshow','Native donor registration; progression eligibility remains donor-derived','PARTIAL')
    category=profile.get('categoryTranslation',{})
    mark('category',category,'STAGED_RUNTIME_UNPROVEN' if category.get('sourceAccurate') else 'APPROXIMATION' if category.get('translated') else 'DONOR_RETAINED')
    for feature,key in [('geometry','requiredGeometry'),('powertrain','automaticStock'),('factoryColours','factoryPaints'),('audio','stockAudio'),('thumbnails','sourceThumbnails'),('mechanicalUpgrades','upgradeCalibration')]:
        if profile.get(key):mark(feature,key,'PARTIAL' if feature=='mechanicalUpgrades' else 'STAGED_RUNTIME_UNPROVEN')
    if profile.get('factoryPaints',{}).get('recipeRequired') is False:mark('factoryColours',profile['factoryPaints'],'APPROXIMATION')
    if profile.get('automaticStock'):
        mark('geometry','automaticStock.geometry');mark('handling','Source compatible physics fields; native-only behavior retained','PARTIAL');mark('pi','Active semantic class interpolation; owned PI not calculated','APPROXIMATION')
    if profile.get('rigidShell'):
        shell=profile['rigidShell'];models=shell.get('sourceModels',[]);static=sum(r.get('conversion',{}).get('strategy')=='STATIC_BIND_POSE_APPROXIMATION' for r in models)
        mark('geometry',dict(sourceSceneModels=len(models),withheld=shell.get('withheld',[]),staticBindPoseApproximations=static,limits='Rest geometry and draw completeness checked; source animation/deformation not reproduced'),'PARTIAL' if shell.get('withheld') else 'APPROXIMATION' if static else 'STAGED_RUNTIME_UNPROVEN')
        
        if profile['rigidShell'].get('includeInterior'):mark('interior','Rigid cabin only; no animated skin/driver IK parity','PARTIAL')
        mark('materials','Native material recipes; source scene AO bindings are not transferred. Source AO/bent-normal channel adaptation and PBR parity remain unsupported.','APPROXIMATION')
    if profile.get('projectorColour'):
        if profile['projectorColour'].get('status')=='NATIVE_BEAM_PROFILE_RETAINED_UNSUPPORTED_SOURCE_MATCH':mark('lights','Native projected beams retained; source RGB and visible lamp mappings unverified','APPROXIMATION')
        else:mark('lights','Projected beam colour only; lamp channels/masks require independent mapping','PARTIAL')
    if profile.get('lampMaterials'):mark('lights',profile['lampMaterials'],'PARTIAL')
    report['dirtMapping']['evidence']='No dedicated source dirt shader/UV adaptation; native material defaults are not source dirt fidelity'
    if profile.get('automaticLivery'):mark('vinylMasks',profile['automaticLivery'],'APPROXIMATION' if profile['automaticLivery']['status']=='ADAPTED_WITH_EMPTY_SOURCE_MASK_APPROXIMATION' else 'STAGED_RUNTIME_UNPROVEN')
    if profile.get('adapters',{}).get('features',{}).get('livery'):mark('vinylMasks','adapters.features.livery')
    if profile.get('sourceVisualUpgrades'):mark('visualUpgrades','sourceVisualUpgrades','PARTIAL' if profile['sourceVisualUpgrades'].get('unsupportedSourceGraphTypes') else 'STAGED_RUNTIME_UNPROVEN')
    if profile.get('steeringAnimation',{}).get('status')=='PARTIAL_NATIVE_STEERING_RUNTIME_UNPROVEN':mark('animations','Native steering at source pivot; independent source controllers/driver IK unresolved','PARTIAL')
    if profile.get('driverAlignment',{}).get('status')=='SOURCE_HIPS_RETARGETED_RUNTIME_UNPROVEN':
        mark('driver',dict(strategy='Source anchor_butt to native Hips controls; cameras unchanged',limits=profile['driverAlignment'].get('limitations',[])),'PARTIAL')
    if report['driver']['status']=='UNIMPLEMENTED' and profile.get('cabinLocators',{}).get('status')=='STAGED_SOURCE_CABIN_LOCATORS_RUNTIME_UNPROVEN':
        report['driver']['evidence']='Source camera/interaction anchors staged; driver Hips and hand clips remain donor-derived'
    for feature in ('driver','mirrors','visualUpgrades','animations','displays'):
        if report[feature]['status']!='UNIMPLEMENTED':continue
        if report[feature]['evidence']:continue
        report[feature]['evidence']='Dedicated conversion and validation still required; donor retention is not source conversion'
    if any(profile.get(k,{}).get('bindings') for k in ('analogGauges','digitalGauges')):mark('displays',{k:profile.get(k) for k in ('analogGauges','digitalGauges')},'PARTIAL')
    if profile.get('piTranslation'):mark('pi',profile['piTranslation'],'APPROXIMATION')
    if profile.get('experimentalSteering'):
        mark('mechanicalUpgrades',dict(calibration=profile.get('upgradeCalibration'),experimentalSteering=profile['experimentalSteering']),'PARTIAL')
    if profile.get('ambientOcclusion'):mark('materials',dict(materialPolicy='Native finish approximations',ambientOcclusion=profile['ambientOcclusion']),'PARTIAL')
    if profile.get('surfaceMapping'):mark('dirtMapping',profile['surfaceMapping'],'PARTIAL')
    if profile.get('rigidShell'):
        proofs=[r.get('conversion',{}).get('uvMapping') for r in profile['rigidShell'].get('sourceModels',[])]
        proofs=[p for p in proofs if p and p.get('samples',0)>0]
        if proofs and profile.get('automaticLivery'):mark('vinylMasks',dict(masks=profile['automaticLivery'],sourceUvModelsVerified=len(proofs),limits='Indexed source UV0-4 and per-mesh transforms checked after serialization; native material/livery rendering still requires gameplay acceptance'),'PARTIAL')
    return dict(schemaVersion=1,status='PARTIAL_CONVERSION_RUNTIME_UNPROVEN',features=report,complete=False,limitations=['Structural verification does not establish render/drive compatibility.','All requested features are enumerated; missing steps remain explicit.'])
