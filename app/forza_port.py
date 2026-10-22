#!/usr/bin/env python3
"""ForzaPort v0.4: offline registration, batch rigid model conversion, scene mapping audit."""
from process_runner import run_process
import argparse, hashlib, json, subprocess, shutil, sys, zipfile, tempfile, re, os
from pathlib import Path
from datetime import datetime, timezone
from worker_process import run as run_python
from input_paths import resolve_input

def hashfile(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def inventory(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        invalid=z.testzip()
        if invalid:raise ValueError(f'Invalid ZIP CRC in {path}: {invalid}')
        return {'path':str(path),'sha256':hashfile(path),'entries':len(names), 'carbins':[n for n in names if n.lower().endswith('.carbin')],
                'modelbins':[n for n in names if n.lower().endswith('.modelbin')],
                'swatchbins':[n for n in names if n.lower().endswith('.swatchbin')],
                'scenes':[n for n in names if n.lower().endswith(('.scene','.scenebin','.xml','.skeld','.clipd','.gr2','.gsf'))]}

def select_parts(source, preferred, limit, all_parts):
    models=source['modelbins']
    if preferred:
        normalized=[s.replace('\\','/').lower() for s in models]
        if len(set(normalized))!=len(normalized):raise ValueError('Ambiguous case/slash-normalized model paths')
        found={s.replace('\\','/').lower():s for s in models}
        absent=[p for p in preferred if p.replace('\\','/').lower() not in found]
        if absent:raise ValueError('Missing requested source modelbins: '+', '.join(absent))
        selected=[found[p.replace('\\','/').lower()] for p in preferred]
    elif all_parts:
        # Exclude animated skeletons and proxy LOD aggregate: single-rigid probe is not their converter.
        selected=[x for x in models if not (re.search(r'skeleton|proxylod', x, re.I))]
    else:
        selected=[s for s in models if s.replace('\\','/').lower()=='scene/exterior/hood/hood_a.modelbin']
    if len(selected)>limit:
        raise ValueError(f'{len(selected)} selected models exceeds --max-parts={limit}; increase deliberately')
    return selected

def normalize_name(name):
    p=Path(name.replace('\\','/'))
    return re.sub(r'[^a-z0-9]+','',p.stem.lower())

def scene_map(source, donor, selected):
    donor_by_name={}
    for x in donor['modelbins']:
        donor_by_name.setdefault(normalize_name(x),[]).append(x)
    selected_set=set(selected)
    rows=[]
    for entry in source['modelbins']:
        candidates=donor_by_name.get(normalize_name(entry),[])
        rows.append({'source_entry':entry,'donor_name_candidates':candidates,
                     'mapping':'NAME_MATCH_UNVERIFIED' if candidates else 'NO_NAME_MATCH',
                     'conversion_selected':entry in selected_set,
                     'scene_linked':False})
    return {'status':'AUDIT_ONLY_NO_CARBIN_REWRITE',
            'source_carbin':source['carbins'],'donor_carbin':donor['carbins'],
            'model_mapping':rows,
            'notes':['Name matches are hints, not validated scene nodes or material bindings.',
                     'Missing donor counterparts may still be valid new scene components.',
                     'No FH2 scene graph or carbin was emitted by this version.']}

def prepared_zip(path, temporary, role):
    if path.is_file():
        if not zipfile.is_zipfile(path):raise ValueError(f'Not a ZIP: {path}')
        return path
    if not path.is_dir():raise ValueError(f'Input is neither directory nor ZIP: {path}')
    if role not in ('source','donor'):raise ValueError('Unknown input role')
    result=Path(temporary)/(role+'.zip')
    if result.exists():raise ValueError('Temporary archive collision: '+str(result))
    with zipfile.ZipFile(result,'w',zipfile.ZIP_STORED,allowZip64=True) as z:
        for f in sorted(path.rglob('*')):
            if f.is_symlink():raise ValueError(f'Symlink not supported: {f}')
            if f.is_file():z.write(f,f.relative_to(path).as_posix())
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path)
    p.add_argument('--database',type=Path,required=True)
    p.add_argument('--donor-id',type=int,required=True)
    p.add_argument('--media-name',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--car-id',type=int)
    p.add_argument('--price',type=int,default=1)
    p.add_argument('--source-zip','--source',dest='source_zip',type=Path,required=True,help='FH6 source ZIP or directory')
    p.add_argument('--donor-zip','--donor',dest='donor_zip',type=Path,required=True,help='FH2 donor ZIP or directory')
    p.add_argument('--part',action='append',help='Exact source modelbin ZIP path; repeatable; default known hood')
    p.add_argument('--max-parts',type=int,default=100)
    p.add_argument('--all-parts',action='store_true',help='Attempt all non-skeleton source modelbins; this does not imply all are compatible')
    p.add_argument('--part-timeout',type=int,default=180,help='Per converter operation timeout in seconds')
    p.add_argument('--skip-geometry',action='store_true',help='Stage DB and manifest without running converter')
    p.add_argument('--no-output-zip',action='store_true',help='Disable automatic sharing ZIP creation')
    a=p.parse_args()
    out=a.output.resolve()
    share_zip=out.with_suffix('.zip')
    if out.exists():p.error('Output directory already exists; choose a new staging directory')
    if not a.no_output_zip and share_zip.exists():p.error(f'Output ZIP already exists: {share_zip}; choose a new output name')
    if a.max_parts<1:p.error('--max-parts must be positive')
    db=resolve_input(a.database);source_input=resolve_input(a.source_zip);donor_input=resolve_input(a.donor_zip)
    for folder in (source_input,donor_input):
        if folder.is_dir() and (out.is_relative_to(folder) or share_zip.is_relative_to(folder)):
            p.error('Output must be outside both input folders')
    tmp=tempfile.TemporaryDirectory(prefix='forza_port041_')
    source=prepared_zip(source_input,tmp.name,'source');donor=prepared_zip(donor_input,tmp.name,'donor')
    src_inv=inventory(source);don_inv=inventory(donor)
    parts=select_parts(src_inv,a.part,a.max_parts,a.all_parts)
    if len(parts)>a.max_parts:p.error('Selected parts exceed --max-parts; increase explicitly')
    if not parts and not a.skip_geometry:p.error('No known safe rigid panel found; specify --part explicitly')
    dotnet=shutil.which('dotnet')
    tool=Path(a.tool or Path(__file__).resolve().parent/'tool'/'ModelProbe.dll')
    if not a.skip_geometry and (not dotnet or not tool.is_file()):p.error('.NET runtime or ModelProbe.dll missing; install .NET 8 or use --skip-geometry')
    # Validate first, stage database using the v0.1 proven non-destructive component.
    run=['--database',str(db),'--donor-id',str(a.donor_id),
         '--media-name',a.media_name,'--output',str(out/'registration'),'--price',str(a.price), '--source-zip',str(source),'--donor-zip',str(donor)]
    if a.car_id is not None:run+=['--car-id',str(a.car_id)]
    out.mkdir(parents=True)
    proc=run_python('registration',run,capture_output=True,text=True)
    if proc.returncode:
        (out/'registration-error.txt').write_text(proc.stderr+'\n'+proc.stdout)
        raise RuntimeError('Registration failed: '+proc.stderr.strip())
    reg=json.loads((out/'registration'/'report.json').read_text())
    manifest={'version':'0.4.1','status':'OFFLINE_STAGING_NOT_INSTALLABLE','created_utc':datetime.now(timezone.utc).isoformat(),
              'identity':{'donor_id':a.donor_id,'new_id':reg['new_id'],'media_name':a.media_name},
              'database':{'path':'registration/gamedbRC.staged.slt','integrity':reg['sqlite_integrity'],'original_unchanged':reg['existing_rows_unchanged']},
              'source':src_inv,'donor':don_inv,'parts':[],'scene_status':'MAPPING_AUDIT_ONLY_NOT_REBUILT',
              'unresolved':['Standalone carbin generation','Scene graph and component owner remapping','Materials and swatchbin conversion',
                            'Animation/IK conversion','Runtime verification','Physics and upgrade source imports','Localization/cameras']}
    (out/'parts').mkdir()
    src_inv['path']=str(source_input);don_inv['path']=str(donor_input)
    mapping=scene_map(src_inv,don_inv,parts)
    (out/'scene_mapping.json').write_text(json.dumps(mapping,indent=2),encoding='utf-8')
    manifest['scene_mapping']='scene_mapping.json'
    manifest['input_kind']={'source':'directory' if source_input.is_dir() else 'zip','donor':'directory' if donor_input.is_dir() else 'zip'}
    for i,part in enumerate(parts):
        dest=out/'parts'/f'part_{i:03}'
        rec={'source_entry':part,'output':str(dest.relative_to(out)),'status':'NOT_RUN'}
        if not a.skip_geometry:
            cmd=[dotnet,str(tool),'--automatic-part-probe',str(source),str(donor),part,str(dest)]

            try: result=run_process(cmd,capture_output=True,text=True,timeout=a.part_timeout)
            except subprocess.TimeoutExpired as e:
                rec['status']='CONVERSION_TIMEOUT'; (out/'parts'/f'part_{i:03}.log').write_text(f'Timed out after {a.part_timeout}s')
                manifest['parts'].append(rec);(out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');continue
            rec['converter_exit_code']=result.returncode
            (out/'parts'/f'part_{i:03}.log').write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
            if result.returncode==0:
                model=dest/Path(part.replace('\\','/')).name
                verification=dest/'geometry.json'

                try: ver=run_process([dotnet,str(tool),'--verify-part-geometry',str(source),part,str(model),str(verification)],capture_output=True,text=True,timeout=a.part_timeout)
                except subprocess.TimeoutExpired:
                    rec['status']='VERIFY_TIMEOUT';manifest['parts'].append(rec);(out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');continue
                (out/'parts'/f'part_{i:03}.verify.log').write_text(ver.stdout+'\n'+ver.stderr,encoding='utf-8')
                rec['geometry_exit_code']=ver.returncode
                if ver.returncode==0 and verification.exists():
                    rec['status']='GEOMETRY_VERIFIED';rec['geometry']=json.loads(verification.read_text())
                    probe=json.loads((dest/'probe-report.json').read_text(encoding='utf-8'))
                    rec['conversion']=dict(strategy='STATIC_BIND_POSE_APPROXIMATION' if probe.get('skinPreview') else 'RIGID_SOURCE',skin=probe.get('skinPreview'),materials=probe['materials'],uvMapping=probe.get('uvMapping'),sourceDrawCount=probe['sourceDrawCount'],outputDrawCount=probe['outputDrawCount'])
                    if probe['sourceDrawCount']!=probe['outputDrawCount']:raise ValueError('Source mesh completeness failed')
                else:rec['status']='GEOMETRY_FAILED'
            else:rec['status']='CONVERSION_FAILED'
        else:rec['status']='SKIPPED_BY_REQUEST'
        manifest['parts'].append(rec)
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # ZIP is created next to (not inside) the staging folder, avoiding recursion.
    # Inputs are deliberately excluded; only generated staging results are packaged.
    if not a.no_output_zip:
        with zipfile.ZipFile(share_zip, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
            for file in sorted(out.rglob('*')):
                if file.is_file():
                    z.write(file, arcname=str(Path(out.name)/file.relative_to(out)))
        with zipfile.ZipFile(share_zip) as z:
            damaged=z.testzip()
            if damaged:raise RuntimeError(f'Output ZIP CRC check failed: {damaged}')
    print(json.dumps({'status':manifest['status'],'new_id':reg['new_id'],'registered_tables':len(reg['tables_cloned']),
                      'parts':[{k:v for k,v in x.items() if k in ('source_entry','status')} for x in manifest['parts']], 'output':str(out), 'share_zip':str(share_zip) if not a.no_output_zip else None},indent=2))
    if any(x['status'] in ('CONVERSION_FAILED','GEOMETRY_FAILED','CONVERSION_TIMEOUT','VERIFY_TIMEOUT') for x in manifest['parts']):return 2
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print('ERROR:',e,file=sys.stderr);sys.exit(1)
