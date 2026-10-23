"""Build supported source aero branches as part of a fresh conversion; never installs."""
from process_runner import run_process
from pathlib import Path
from contextlib import closing
import json,sqlite3,subprocess,zipfile,shutil
from visual_upgrade_plan import plan
from visual_upgrade_audit import audit as removal_audit
from source_visual_upgrades import stage as add_choices,audit as addition_audit,TABLES

def stage(source_db,source_zip,target_db,sid,tid,own,native_zip,tool,output):
    own,output=Path(own),Path(output)
    if output.exists():raise FileExistsError('Fresh visual-upgrade staging directory required')
    output.mkdir(parents=True)
    run=lambda *args:run_process(['dotnet',str(tool),*map(str,args)],check=True)
    with zipfile.ZipFile(source_zip) as z:
        entries=[n for n in z.namelist()if n.lower().endswith('.carbin')]
        if len(entries)!=1:raise ValueError('Ambiguous source scene')
        scene=output/'source.carbin';scene.write_bytes(z.read(entries[0]))
    inventory_path=output/'source-inventory.json';run('--source-upgrade-inventory',scene,inventory_path)
    inventory=json.loads(inventory_path.read_text());converted={};unsupported=[]
    from bodykit_graph import analyse,reconcile_shared
    with closing(sqlite3.connect(Path(source_db).resolve().as_uri()+'?mode=ro',uri=True)) as source:
        body_owners=dict(source.execute('SELECT Id,CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=?',(sid,)))
        stock=source.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1',(sid,)).fetchall()
        inventory,reconciliation=reconcile_shared(inventory,source,sid,body_owners)
    if len(stock)!=1:raise ValueError('Ambiguous source body owner')
    (output/'shared-selector-report.json').write_text(json.dumps(reconciliation,indent=2))
    (output/'source-inventory-normalized.json').write_text(json.dumps(inventory,indent=2))
    body_graph=analyse(inventory,stock[0][0],body_owners)
    (output/'source-body-graph.json').write_text(json.dumps(body_graph,indent=2))
    if inventory['ordinal']!=sid:raise ValueError('Source scene/database identity mismatch')
    if body_graph['requiresBodyOwnerMigration']:
        from bodykit_conversion import stage as stage_bodykits
        report=stage_bodykits(source_db,source_zip,target_db,sid,tid,own,native_zip,tool,output,inventory,body_graph,run)
        report["sharedSelectorReconciliation"]=reconciliation
        return report
    for part in inventory['parts']:
        if part['type'] not in TABLES:
            if any(not u['IsStock'] for u in part['upgrades']):unsupported.append(part['type'])
            continue
        stocks=[u['Id']for u in part['upgrades']if u['IsStock']]
        if len(stocks)!=1:raise ValueError('Ambiguous stock visual branch')
        for upgrade in part['upgrades']:
            if upgrade['IsStock']:continue
            if not upgrade['ParentIsStock']:raise ValueError('Body-swap visual graph requires separate adapter')
            paths=[m['Path']for m in upgrade['models']]+[m['Path']for m in part['shared']if upgrade['Id'] in m['UpgradeIds']]
            for path in paths:
                key=path.lower()
                if key in converted:continue
                normalized=path.replace('\\','/');prefix='/cars/'+inventory['media'].lower()+'/'
                if prefix not in normalized.lower():raise ValueError('External library visual model requires adapter')
                entry=normalized[normalized.lower().index(prefix)+len(prefix):]
                if '..' in Path(entry).parts or ':' in entry or Path(entry).is_absolute():raise ValueError('Unsafe visual model path')
                part_dir=output/('model-'+str(len(converted)))
                from visual_model_conversion import convert
                existing=own/'source_shell'/entry
                if existing.is_file():
                    run('--verify-part-geometry',source_zip,entry,existing,output/('reused-geometry-'+str(len(converted))+'.json'));model=existing
                else:model=convert(run,source_zip,native_zip,entry,part_dir)
                converted[key]=str(model.resolve())
    with sqlite3.connect(Path(source_db).resolve().as_uri()+'?mode=ro',uri=True) as s,sqlite3.connect(target_db) as t,sqlite3.connect(output/'before.slt') as before:
        t.backup(before);removals=plan(s,t,sid,tid);(output/'removals.json').write_text(json.dumps(removals,indent=2))
        for row in removals['choices']:
            if row['action']=='withhold-unconverted-donor-choice':t.execute('DELETE FROM "'+row['table']+'" WHERE Id=? AND IsStock=0',(row['targetPart'],))
        t.commit();t.row_factory=None;removal_audit(before,t,removals['choices'],tid)
        with sqlite3.connect(output/'after-removal.slt') as clean:
            t.backup(clean);additions=add_choices(s,t,sid,tid,inventory,converted);t.commit();t.row_factory=None;addition_audit(clean,t,additions,tid)
    (output/'additions.json').write_text(json.dumps(additions,indent=2))
    current=own/(own.name+'.carbin')
    candidates=list(own.glob('*.carbin'))
    if len(candidates)!=1:raise ValueError('Ambiguous target scene')
    current=candidates[0];clean_scene=output/'clean.carbin';run('--prune-visual-choices',current,output/'removals.json',clean_scene)
    graph=output/'graph';run('--source-visual-graph',source_zip,scene,clean_scene,output/'additions.json',graph)
    shutil.copy2(next(graph.glob('*.carbin')),current)
    for p in graph.rglob('*.modelbin'):
        dest=own/p.relative_to(graph);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    return dict(status='SUPPORTED_SOURCE_AERO_STAGED_RUNTIME_UNPROVEN',bindings=additions['bindings'],sharedSelectorReconciliation=reconciliation,sceneGraph=json.loads((graph/'graph-report.json').read_text()),menuFallbacks=additions.get('menuFallbacks',[]),removedDonorChoices=sum(r['action']=='withhold-unconverted-donor-choice'for r in removals['choices']),unsupportedSourceGraphTypes=unsupported,limits=additions['limits']+['Supported skinned visual attachments use audited static rest geometry, not source animation.'])
