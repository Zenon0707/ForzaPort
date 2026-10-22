"""Fresh source body-graph conversion using existing generic geometry adapters."""
from pathlib import Path
from contextlib import closing
import json,shutil,sqlite3
from bodykit_adapter import stage as migrate

def stage(source_db,source_zip,target_db,sid,tid,own,native_zip,tool,output,inventory,graph,run):
    own=Path(own);output=Path(output);converted={}
    # A body kit must use a helper that can serialize the complete graph.
    from process_runner import run_process
    caps=run_process(['dotnet',str(tool),'--conversion-capabilities'],capture_output=True,text=True,check=True)
    if not json.loads(caps.stdout).get('bodyKitGraph'):raise ValueError('Body-kit conversion needs the matching updated ModelProbe helper; select the new Dependencies folder in Settings')
    prefix='/cars/'+inventory['media'].lower()+'/'
    for part in inventory['parts']:
        paths=[m['Path'] for u in part['upgrades'] for m in u['models']]+[m['Path'] for m in part['shared']]
        for path in paths:
            if path.lower() in converted:continue
            normalized=path.replace('\\','/');at=normalized.lower().find(prefix)
            if at<0:raise ValueError('External body-kit model requires a library adapter: '+path)
            entry=normalized[at+len(prefix):]
            if '..' in Path(entry).parts or ':' in entry or Path(entry).is_absolute():raise ValueError('Unsafe body model path')
            existing=own/'source_shell'/entry
            if existing.is_file():model=existing
            else:
                part_dir=output/('kit-model-'+str(len(converted)))
                from visual_model_conversion import convert
                model=convert(run,source_zip,native_zip,entry,part_dir)
            run('--verify-part-geometry',source_zip,entry,model,output/('kit-geometry-'+str(len(converted))+'.json'))
            converted[path.lower()]=str(model.resolve())
    working=output/'bodykits.slt';shutil.copy2(target_db,working)
    with closing(sqlite3.connect(Path(source_db).resolve().as_uri()+'?mode=ro',uri=True)) as source,closing(sqlite3.connect(working)) as target:
        report=migrate(source,target,sid,tid,inventory,graph,converted);target.commit()
        report['limits'].append('Supported skinned visual attachments use audited static model-root rest geometry; source skin animations are not reproduced.')
        if target.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Body migration integrity failed')
    plan=output/'bodykit-plan.json';plan.write_text(json.dumps(report,indent=2))
    current=list(own.glob('*.carbin'))
    if len(current)!=1:raise ValueError('Ambiguous target scene')
    graph_out=output/'bodykit-graph'
    run('--source-visual-graph',source_zip,output/'source.carbin',current[0],plan,graph_out)
    report['sceneGraph']=json.loads((graph_out/'graph-report.json').read_text())
    if report['sceneGraph'].get('nativeAttachmentFallbacks'):
        report['limits'].append('Compatible native articulated attachments retained with semantic bone matching; see sceneGraph.nativeAttachmentFallbacks. These are not source-accurate geometry.')
    shutil.copy2(next(graph_out.glob('*.carbin')),current[0])
    for model in graph_out.rglob('*.modelbin'):
        destination=own/model.relative_to(graph_out);destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(model,destination)
    shutil.copy2(working,target_db)
    (output/'additions.json').write_text(json.dumps(report,indent=2))
    return report
