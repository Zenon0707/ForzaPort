"""Build an experimental FH5 stock shell/cabin on explicit native donor physics. No installation."""
from process_runner import run_process
from pathlib import Path
from contextlib import closing
from collections import Counter
import argparse,json,hashlib,sqlite3,shutil,subprocess,zipfile
from roster_plan import locate,MOUNT
from worker_process import run
from asset_package import finalize
from package_validation import validate
from granny_bind_adapter import stage as bind
from native_motion_adapter import stage as motion
from thumbnail_adapter import source_image
from visual_upgrade_plan import TABLES

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tool_run(tool,*args):run_process(['dotnet',str(tool),*map(str,args)],check=True,capture_output=True)

def build(a):
    output=a.output.resolve()
    if output.exists():raise FileExistsError('Fresh FH5 preview output required')
    root=locate(a.test_root);mount=root/MOUNT;baseline=mount/'mediapc/stripped/gamedbRC.slt';tool=a.tool.resolve();source=a.source_zip.resolve()
    with closing(sqlite3.connect(baseline.as_uri()+'?mode=ro',uri=True)) as db:
        donor=db.execute('SELECT MediaName FROM Data_Car WHERE Id=?',(a.donor_id,)).fetchone()
        if not donor:raise ValueError('Native donor absent')
        if db.execute('SELECT 1 FROM Data_Car WHERE lower(MediaName)=lower(?)',(a.media_name,)).fetchone():raise ValueError('Preview identity already registered')
    native=mount/'media/cars'/(donor[0].lower()+'.zip')
    digest=sha(source);output.mkdir(parents=True);package=output/'package'
    run('native_clone',['--tool',str(tool),'--database',str(baseline),'--mount',str(mount),'--donor-zip',str(native),'--donor-id',str(a.donor_id),'--media-name',a.media_name,'--display-name',a.name,'--output',str(package)],check=True,capture_output=True)
    meta=json.loads((package/'package.json').read_text());meta['automaticBuildState']='INCOMPLETE';(package/'package.json').write_text(json.dumps(meta,indent=2))
    own=package/'files/mediapc/cars'/a.media_name.lower()
    tool_run(tool,'--probe-source-models','FH5',source,output/'models.json',output/'models')
    probe=json.loads((output/'models.json').read_text())
    if probe['failures']:raise ValueError('FH5 model conversion has failures; no partial installable package')
    stage=output/'scene';tool_run(tool,'--fh5-driving-preview',source,native,own,output/'models',stage)
    report=json.loads((stage/'preview-report.json').read_text());requests=json.loads((stage/'texture-requests.json').read_text())
    for p in (stage/'source_shell').rglob('*.modelbin'):
        dest=own/p.relative_to(stage);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    for name in (a.media_name+'.carbin','ManufacturerColors.bin'):shutil.copy2(stage/name,own/name)
    bind_report=bind(stage/'native-skeleton.gr2',stage/'bind-plan.json',a.granny_dll,output/'skeleton.gr2',tool)
    for p in own.rglob('*_skeleton.modelbin'):shutil.copy2(stage/'skeleton.modelbin',p)
    for p in own.rglob('*_skeleton.gr2'):shutil.copy2(output/'skeleton.gr2',p)
    clips=[]
    for p in sorted((own/'Animations').glob('*.gr2')):
        dest=output/'clips'/p.name;r=motion(p,stage/'bind-plan.json',a.granny_dll,dest,tool);shutil.copy2(dest,p);clips.append(dict(file=p.name,**r))
    with zipfile.ZipFile(native) as z:template=next(n for n in z.namelist() if n.lower().endswith('hood_a_ao.swatchbin'))
    textures=[]
    for i,(entry,relative) in enumerate(requests.items()):
        texture=output/'textures'/str(i);tool_run(tool,'--texture-resize',native,source,texture,a.texture_runtime,template,entry)
        validation=json.loads((texture/'validation.json').read_text())
        if not all(r['roundtripExact'] for r in validation['rows']):raise ValueError('FH5 texture roundtrip failed')
        dest=own/'source_textures'/relative;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(texture/'converted.swatchbin',dest);textures.append(dict(source=entry,validation=validation))
    palette_path=output/'source-colors.json';tool_run(tool,'--manufacturer-colors',source,palette_path);palettes=json.loads(palette_path.read_text())['Groups']
    dbpath=package/'files/mediapc/stripped/gamedbRC.slt';removed=[]
    with closing(sqlite3.connect(dbpath)) as db,db:
        cid=meta['newCarId'];db.execute('UPDATE Data_Car SET Year=? WHERE Id=?',(a.year,cid))
        body=db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1',(cid,)).fetchone()[0]
        for table,key in TABLES.items():
            owner=cid if key=='Ordinal' else body
            rows=db.execute('SELECT Id FROM "'+table+'" WHERE "'+key+'"=? AND IsStock=0',(owner,)).fetchall();removed.extend((table,r[0]) for r in rows)
            db.execute('DELETE FROM "'+table+'" WHERE "'+key+'"=? AND IsStock=0',(owner,))
        db.row_factory=sqlite3.Row;old=dict(db.execute('SELECT * FROM Combo_Colors WHERE Ordinal=? ORDER BY Sequence LIMIT 1',(cid,)).fetchone())
        native_colors=[tuple(r) for r in db.execute('SELECT DISTINCT RGB,ColorClassId,Metallic FROM Combo_Colors WHERE Ordinal!=?',(cid,))]
        if not native_colors:raise ValueError('Native colour classes unavailable')
        colors=json.loads((stage/'palette-report.json').read_text())
        db.execute('DELETE FROM Combo_Colors WHERE Ordinal=?',(cid,))
        nextid=db.execute('SELECT coalesce(max(ID),0)+1 FROM Combo_Colors').fetchone()[0]
        for sequence,color in enumerate(colors,1):
            channels=[round(v*255) for v in color['rgb']];rgb=channels[0]<<16|channels[1]<<8|channels[2]
            closest=min(native_colors,key=lambda r:sum((((r[0]>>shift)&255)-v)**2 for shift,v in zip((16,8,0),channels)))
            row=dict(old);row.update(ID=nextid,Sequence=sequence,RGB=rgb,Metallic=closest[2],ColorClassId=closest[1]);nextid+=1
            db.execute('INSERT INTO Combo_Colors('+','.join('"'+k+'"' for k in row)+') VALUES('+','.join('?' for _ in row)+')',list(row.values()))
        mass=[dict(r) for r in db.execute('SELECT Mass,InitialMass,CMHeight,CMBackFront,CMLeftRight FROM List_UpgradeCarBodyWeight WHERE CarBodyID=? AND IsStock=1',(body,))]
    thumbnail=None
    if a.thumbnail_archive:
        if a.source_id is None:raise ValueError('Explicit source thumbnail ID required')
        thumbnail=source_image(mount/'media/stripped/RC0.zip',f'Thumbnail_{a.donor_id}_Big.swatchbin',a.thumbnail_archive,a.source_id,meta['newCarId'],package/'files',output/'thumbnail',tool,a.texture_runtime)
    tool_run(tool,'--rebase-native-assets',own,meta['donorMedia'],meta['newMedia'],output/'rebase.json')
    from cockpit_adapter import stage as cockpit_stage
    report['cockpitDetail']=cockpit_stage(own,output/'cockpit-detail',tool)
    finalize(package/'files',meta['newMedia'],meta['donorMedia'])
    with closing(sqlite3.connect(baseline.as_uri()+'?mode=ro',uri=True)) as before,closing(sqlite3.connect(dbpath)) as after:
        for (table,) in before.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
            query='SELECT * FROM "'+table+'"'
            if Counter(before.execute(query))-Counter(after.execute(query)):raise ValueError('Existing database rows changed: '+table)
        if after.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity failed')
    report.update(sourceSHA256=digest,sourceGame='FH5',physicsProvenance='NATIVE_DONOR_RETAINED_NO_READABLE_FH5_DATABASE',physicsMass=mass,bind=bind_report,clips=clips,textures=textures,thumbnail=thumbnail,withheldDonorVisualChoices=removed,originalDatabaseRowsPreserved=True)
    if sha(source)!=digest:raise ValueError('Source archive changed while building')
    meta.update(automaticBuildState='COMPLETE',status='FH5_DONOR_PHYSICS_DRIVING_TEST_RUNTIME_UNPROVEN',sourceCar=dict(mediaName=source.stem,sourceGame='FH5',databaseAvailable=False),fh5Preview=report,limitations=report['limits']+['Native donor wheels, brakes, collision, driver clips and cameras retained; unmapped factory finishes use nearest native paints.','FH5 KITT scanner and pursuit-mode controls are not translated.'])
    lib=mount/'media/cars/_library/Materials.zip';meta['dependencyFiles'].append(dict(path=lib.relative_to(mount).as_posix(),sha256=sha(lib)))
    (package/'package.json').write_text(json.dumps(meta,indent=2));(package/'payload.json').write_text(json.dumps([dict(path=p.relative_to(package/'files').as_posix(),sha256=sha(p),size=p.stat().st_size) for p in sorted((package/'files').rglob('*')) if p.is_file()],indent=2))
    validate(package)
    from registration_delta import seal
    seal(package,baseline,mount)
    result=validate(package);(output/'validation.json').write_text(json.dumps(result,indent=2));(output/'preview-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(package=str(package),status=result['status'],models=report['models'],interiorModels=report['interiorModels']),indent=2));return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('test-root','source-zip','tool','granny-dll','texture-runtime','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--donor-id',type=int,required=True);p.add_argument('--media-name',required=True);p.add_argument('--name',required=True);p.add_argument('--year',type=int,required=True);p.add_argument('--thumbnail-archive',type=Path);p.add_argument('--source-id',type=int);build(p.parse_args())
