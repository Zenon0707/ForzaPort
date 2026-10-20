"""Build the standalone Windows desktop; run with a prepared build environment."""
from pathlib import Path
import argparse,subprocess,sys
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dist',default='dist');p.add_argument('--work',default='build');a=p.parse_args()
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
(out/'README.txt').write_text('ForzaPort workshop preview\n\nDouble-click ForzaPort.exe. Python is included.\nBuild supported FH6 packages or experimental FH5 donor previews; export and install are separate actions.\nSelect your locally prepared ModelProbe DLL and conversion resources. Requires .NET 8 for conversion.\nFull feature coverage and gameplay compatibility are not guaranteed.\nExisting sealed single-car packages can be verified, installed and undone.\nUse a dedicated test copy and keep receipts/backups. This preview is unsigned.\n\nhttps://github.com/Zenon0707/ForzaPort\n',encoding='utf-8')
