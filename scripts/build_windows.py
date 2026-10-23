"""Build the standalone Windows desktop; run with a prepared build environment."""
from pathlib import Path
import argparse,subprocess,sys
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dist',default='dist');p.add_argument('--work',default='build');p.add_argument('--zip',action='store_true',help='Create a ZIP containing only the app, build identity and notices');a=p.parse_args()
root=Path(__file__).resolve().parents[1]
modules=[p.stem for p in (root/'app').glob('*.py') if not p.stem.startswith('test_') and p.stem!='desktop']
command=[sys.executable,'-m','PyInstaller','--onefile','--noconfirm','--windowed','--noupx','--name','ForzaPort','--paths',str(root/'app'),'--distpath',str(Path(a.dist).resolve()),'--workpath',str(Path(a.work).resolve()),'--specpath',str(Path(a.work).resolve())]
for module in modules:command+=['--hidden-import',module]
for data in (root/'app').glob('*.json'):command+=['--add-data',str(data)+__import__('os').pathsep+'.']
if (root/'app/profiles').is_dir():command+=['--add-data',str(root/'app/profiles')+__import__('os').pathsep+'profiles']
# Keep unrelated SDK/game/agent runtime DLL directories out of dependency discovery.
import os
build_env=os.environ.copy();win=Path(os.environ.get('SystemRoot','C:/Windows'))
build_env['PATH']=os.pathsep.join(map(str,[Path(sys.base_prefix),Path(sys.base_prefix)/'DLLs',Path(sys.prefix)/'Scripts',win/'System32',win]))
subprocess.run([*command,str(root/'app/desktop.py')],check=True,env=build_env)

# Ship the notices with the exact executable build.
import shutil,importlib.metadata
out=Path(a.dist).resolve();licenses=out/'licenses';licenses.mkdir(exist_ok=True)
shutil.copy2(Path(sys.base_prefix)/'LICENSE.txt',licenses/'Python.txt')
for name in ['Tcl.txt','Tk.txt']:shutil.copy2(root/'scripts/licenses'/name,licenses/name)
pillow=importlib.metadata.distribution('Pillow')
for notice in pillow.files:
    if '/licenses/' in str(notice):
        dest=licenses/'Pillow'/str(notice).split('/licenses/',1)[1];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(pillow.locate_file(notice),dest)
dist=importlib.metadata.distribution('pyinstaller')
notice=next(f for f in dist.files if str(f).endswith('licenses/COPYING.txt'))
shutil.copy2(dist.locate_file(notice),licenses/'PyInstaller.txt')
shutil.copy2(root/'CREDITS.md',out/'CREDITS.md')
shutil.copy2(root/'scripts/licenses/Python-ThirdParty.html',licenses/'Python-ThirdParty.html')
shutil.copy2(root/'docs/RELEASE_CANDIDATE.md',out/'RELEASE_CANDIDATE.md')
(out/'README.txt').write_text("""ForzaPort 0.10.16.2 - experimental suspension and steering RC

Double-click ForzaPort.exe. Python is included.

First use:
1. In Settings, select your exact Azimuth 0.9.10 folder. 0.9.9 is unsupported.
   The GUI offers required runtime/config preparation automatically before Convert or Add Car.
   Standard runtime: official Extra Options 0.2.98; recognized legacy upgrades have backup/undo.
   Runtime setup refuses other proxy DLLs and preserves vendor game files; receipt supports undo.
   Colocated ModelProbe, TextureRuntime and SourceResources folders are detected automatically.
2. Select source materials and the texture runtime; FH6 also needs a readable source database.
3. Click Check conversion setup. Conversion needs .NET 8 and the matching helper dependencies.
4. Select one car ZIP and click Convert archive. Building does not install the converted car.
5. Review coverage, then export, verify or install separately. Keep receipts and rollback backups.

The EXE includes Python; .NET 8 is installed separately.
Prepared dependencies are automatically detected beside the EXE. Keep their notices and credits.
Source game archives, materials and the readable database come from your own installation.
Settings are saved for the current Windows user. The EXE is unsigned.
Read RELEASE_CANDIDATE.md for prerequisites, build steps, test evidence and release blockers.
Unsupported source structures can stop a build. Offline validation does not prove gameplay.
Factory finishes and audio use documented native approximations; driver/animations remain partial.
Multiple-ZIP jobs produce incremental packages that Add Car can install successively.
New exports contain a registration delta, never the developer database. Add Car allocates recipient IDs.
Undo refuses changed/dependent records and requires confirmation the car is unused by saves.

https://github.com/Zenon0707/ForzaPort
""",encoding='utf-8')

# Record exactly which source produced this binary without bundling local paths.
import hashlib,json,zipfile
revision=subprocess.run(['git','rev-parse','HEAD'],cwd=root,capture_output=True,text=True,check=True).stdout.strip()
dirty=bool(subprocess.run(['git','status','--porcelain'],cwd=root,capture_output=True,text=True,check=True).stdout.strip())
# Audit native dependencies selected by PyInstaller and publish path-free provenance.
import ast
analysis=ast.literal_eval((Path(a.work).resolve()/'ForzaPort/Analysis-00.toc').read_text(encoding='utf-8'))
base=Path(sys.base_prefix).resolve();native_files=[]
# Pillow introduces wheel-owned decoders. Approve exact RECORD-listed files only,
# checking their recorded digest rather than trusting the whole site-packages tree.
import base64
pillow_native={Path(pillow.locate_file(f)).resolve():f.hash for f in pillow.files if str(f).lower().endswith(('.pyd','.dll'))}
def inspect(value):
    if isinstance(value,(list,tuple)):
        if len(value)==3 and isinstance(value[0],str) and isinstance(value[1],str) and value[2] in ('BINARY','EXTENSION'):
            source=Path(value[1]).resolve()
            digest=hashlib.sha256(source.read_bytes()).digest();origin='CPython build installation; see accompanying notices'
            if not source.is_relative_to(base):
                record=pillow_native.get(source)
                if not record or record.mode!='sha256' or record.value!=base64.urlsafe_b64encode(digest).decode().rstrip('='):
                    raise ValueError('Unapproved native binary origin: '+value[0]+'; use a clean official CPython build environment')
                origin='Pillow '+pillow.version+' wheel; RECORD digest verified; see Pillow notices'
            native_files.append(dict(name=value[0],sha256=digest.hex(),origin=origin))
        else:
            for child in value:inspect(child)
inspect(analysis)
(out/'DEPENDENCIES.json').write_text(json.dumps(dict(pythonVersion=sys.version.split()[0],pyinstallerVersion=importlib.metadata.version('pyinstaller'),
    buildRequirements='scripts/requirements-build.txt',bundledNativeFiles=native_files,
    external=['.NET 8 x64 runtime','Complete matching prepared ModelProbe helper folder','granny2_x64.dll','Texture runtime xg_x.dll and kernelx.dll','Native Xbox One PC xg.dll for AO; not Azimuth adapter','User-owned game files and readable source database'],
    distributionStatus='Maintainer confirms supplied dependency licences/permissions; retain notices and credits',
    runtimeCompatibility='Evaluation checkpoint; clean-machine conversion and gameplay acceptance remain separate'),indent=2),encoding='utf-8')
(out/'BUILD.json').write_text(json.dumps(dict(sourceRevision=revision,workingTreeModified=dirty,
    executableSha256=hashlib.sha256((out/'ForzaPort.exe').read_bytes()).hexdigest(),
    scope='Development app only; conversion dependencies separately supplied'),indent=2),encoding='utf-8')
if a.zip:
    archive=out.with_suffix('.zip')
    if archive.exists():raise FileExistsError('Archive already exists: '+str(archive))
    # Explicit allowlist prevents developer setup/preferences/logs entering a release.
    files=[out/n for n in ('ForzaPort.exe','README.txt','CREDITS.md','BUILD.json','DEPENDENCIES.json','RELEASE_CANDIDATE.md')]
    files+=sorted(p for p in licenses.iterdir() if p.is_file())
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for file in files:z.write(file,file.relative_to(out))
    print('App-only ZIP: '+str(archive))
