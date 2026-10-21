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
subprocess.run([*command,str(root/'app/desktop.py')],check=True)

# Ship the notices with the exact executable build.
import shutil,importlib.metadata
out=Path(a.dist).resolve();licenses=out/'licenses';licenses.mkdir(exist_ok=True)
shutil.copy2(Path(sys.base_prefix)/'LICENSE.txt',licenses/'Python.txt')
for name in ['Tcl.txt','Tk.txt']:shutil.copy2(root/'scripts/licenses'/name,licenses/name)
dist=importlib.metadata.distribution('pyinstaller')
notice=next(f for f in dist.files if str(f).endswith('licenses/COPYING.txt'))
shutil.copy2(dist.locate_file(notice),licenses/'PyInstaller.txt')
shutil.copy2(root/'CREDITS.md',out/'CREDITS.md')
(out/'README.txt').write_text("""ForzaPort development preview

Double-click ForzaPort.exe. Python is included.

First use:
1. In Settings, select your FH2/Azimuth folder and separately prepared ModelProbe DLL.
2. Select source materials and the texture runtime; FH6 also needs a readable source database.
3. Click Check conversion setup. Conversion needs .NET 8 and the matching helper dependencies.
4. Select one car ZIP and click Build car package. Building does not install anything.
5. Review coverage, then export, verify or install separately. Keep receipts and rollback backups.

No source game assets, ModelProbe/vendor libraries or private setup files are bundled.
Settings are saved locally; they are not automatically discovered on another PC.
This unsigned preview is not a self-contained converter distribution.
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
(out/'BUILD.json').write_text(json.dumps(dict(sourceRevision=revision,workingTreeModified=dirty,
    executableSha256=hashlib.sha256((out/'ForzaPort.exe').read_bytes()).hexdigest(),
    scope='Development app only; conversion dependencies separately supplied'),indent=2),encoding='utf-8')
if a.zip:
    archive=out.with_suffix('.zip')
    if archive.exists():raise FileExistsError('Archive already exists: '+str(archive))
    # Explicit allowlist prevents developer setup/preferences/logs entering a release.
    files=[out/n for n in ('ForzaPort.exe','README.txt','CREDITS.md','BUILD.json')]
    files+=sorted(licenses.glob('*.txt'))
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for file in files:z.write(file,file.relative_to(out))
    print('App-only ZIP: '+str(archive))
