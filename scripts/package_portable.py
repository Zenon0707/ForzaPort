"""Create an EXE-first portable folder. Private game/vendor resources are opt-in."""
from pathlib import Path
import argparse,json,hashlib,shutil

def package(app,resources,output,private=False,tools=False):
    app=Path(app).resolve();resources=Path(resources).resolve();output=Path(output).resolve()
    if output.exists():raise FileExistsError(output)
    if not (app/'ForzaPort.exe').is_file():raise ValueError('Built EXE missing')
    output.mkdir(parents=True);deps=output/'Dependencies';deps.mkdir()
    shutil.copy2(app/'ForzaPort.exe',output/'ForzaPort.exe')
    source=Path(__file__).resolve().parents[1]
    shutil.copy2(source/'README.md',output/'README.txt')
    notices=deps/'Notices';notices.mkdir()
    for name in ['BUILD.json','DEPENDENCIES.json','CREDITS.md','RELEASE_CANDIDATE.md']:
        if (app/name).is_file():shutil.copy2(app/name,notices/name)
    shutil.copytree(app/'licenses',notices/'licenses')
    runtime=resources/'Runtime'
    if not (runtime/'winmm.dll').is_file():raise ValueError('Verified runtime payload missing')
    shutil.copytree(runtime,deps/'Runtime')
    if (resources/'ExperimentalRuntime/winmm.dll').is_file():shutil.copytree(resources/'ExperimentalRuntime',deps/'ExperimentalRuntime')
    for name in ['ModelProbe','TextureRuntime','SourceResources']:
        src=resources/name;dst=deps/name
        if (private or (tools and name!='SourceResources')) and src.is_dir():shutil.copytree(src,dst)
        else:dst.mkdir()
    (deps/'SETUP.txt').write_text('''Keep this Dependencies folder beside ForzaPort.exe.
Resources are detected automatically when supplied in these locations:

ModelProbe/ModelProbe.dll - complete matching helper and its dependencies.
TextureRuntime/xg_x.dll and kernelx.dll - separately supplied texture libraries.\nTextureRuntime/xg.dll - native Xbox One PC XG library for AO alpha adaptation.\nThis is not Azimuth's similarly named adapter; never copy it into the game.
SourceResources/gamedbRC.decrypted.sqlite - your readable FH6 database.
SourceResources/Materials.zip - your FH6 source materials archive.
Runtime/ - supplied official Extra Options runtime, license and corresponding source.

Install Microsoft .NET 8 x64 Runtime separately. Python is already in the EXE.
Choose your FH2/Azimuth folder in Settings; no directory is hardcoded.
Missing resources are explained by Check setup. Advanced paths support other locations.

Keep all supplied notices, credits and runtime corresponding source.
Each tester supplies their own game archives, source database and materials.
An exported converted package does not acquire newer conversion fixes on install:
reconvert its original source archive to apply those fixes.
''')
    inventory=[]
    for p in sorted(output.rglob('*')):
        if p.is_file():inventory.append(dict(path=p.relative_to(output).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size))
    (deps/'MANIFEST.json').write_text(json.dumps(dict(privateResourcesIncluded=private,preparedToolsIncluded=tools or private,files=inventory),indent=2))
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['app','resources','output']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--include-private-resources',action='store_true')
    parser.add_argument('--include-prepared-tools',action='store_true',help='Include maintainer-cleared helper/texture tools, excluding user game database/materials')
    args=parser.parse_args();print(package(args.app,args.resources,args.output,args.include_private_resources,args.include_prepared_tools))
