"""Build the opt-in generic steering overlay against the pinned official EO source."""
import argparse, hashlib, json, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE_SHA='c414b239e7e564c463d59fb98c5fa2452bc707321753c2a06729565dfe01b49d'

def build(archive, zig, work, output):
    archive,zig,work,output=map(lambda p:Path(p).resolve(),(archive,zig,work,output))
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Official source archive differs from reviewed runtime baseline')
    if work.exists() or output.exists():raise FileExistsError('Fresh runtime work/output required')
    work.mkdir(parents=True);output.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            rel=Path(*Path(info.filename).parts[1:])
            if not rel.parts or info.is_dir():continue
            if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe source archive')
            dest=work/rel;dest.parent.mkdir(parents=True,exist_ok=True);data=z.read(info)
            if dest.suffix in ('.c','.h','.py','.def'):data=data.replace(b'\r\r\n',b'\n').replace(b'\r\n',b'\n')
            dest.write_bytes(data)
    for name in ('steering.c','steering_policy.h'):shutil.copy2(ROOT/'runtime/steering'/name,work/'features'/name)
    def edit(name,old,new):
        p=work/name;text=p.read_text()
        if text.count(old)!=1:raise ValueError('Unsupported upstream integration point: '+name)
        p.write_text(text.replace(old,new))
    edit('features.h','#endif','extern PatchDefinition fp_steering_patches[7];\nvoid fp_steering_prepare(unsigned char *image);\n#endif')
    edit('build.py','COMMON_SOURCES = [','COMMON_SOURCES = [\n    "features/steering.c",')
    edit('patch_engine.c','&aero_tuning_hook_patches[0],', ''.join('&fp_steering_patches['+str(i)+'],\n' for i in range(7))+'&aero_tuning_hook_patches[0],')
    edit('patch_engine.c','aero_tuning_prepare_hooks(game_image);','aero_tuning_prepare_hooks(game_image);\n    fp_steering_prepare(game_image);')
    edit('extra_options.h','#define MOD_VERSION "0.2.98"','#define MOD_VERSION "0.2.98.16"')
    subprocess.run([sys.executable,str(work/'build.py'),str(zig),'--azimuth','--output',str(output/'winmm.dll'),'--build-dir',str(work/'objects')],check=True)
    shutil.copy2(work/'LICENSE',output/'LICENSE')
    (work/'FORZAPORT-STEERING.md').write_text('ForzaPort optional generic steering overlay. GPL-3.0-or-later. No anti-lag, vehicle-specific IDs or rear-wheel physics hooks. Runtime acceptance unverified.\n')
    with zipfile.ZipFile(output/'SOURCE.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(work.rglob('*')):
            if p.is_file() and not p.is_relative_to(work/'objects') and p.suffix not in ('.dll','.inputs','.pyc'):z.write(p,'ForzaPortSteering/'+str(p.relative_to(work)).replace('\\','/'))
    digest=hashlib.sha256((output/'winmm.dll').read_bytes()).hexdigest()
    (output/'PROVENANCE.json').write_text(json.dumps(dict(base='Official Extra Options 0.2.98',version='0.2.98.16-experimental',officialSourceSHA256=SOURCE_SHA,officialCommit='26225c079b65b5307f0acc46f5ffdce2a6d8e097',winmmSHA256=digest,sourceSHA256=hashlib.sha256((output/'SOURCE.zip').read_bytes()).hexdigest(),runtimeVerified=False),indent=2))
    (ROOT/'app/experimental_runtime.json').write_text(json.dumps(dict(sha256=digest,profile='ForzaPort experimental steering on Extra Options 0.2.98'),indent=2))
    print('Built opt-in steering runtime:',digest)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('archive','zig','work','output'):p.add_argument('--'+key,required=True)
    a=p.parse_args();build(a.archive,a.zig,a.work,a.output)
