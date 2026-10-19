"""Build the standalone Windows desktop; run with a prepared build environment."""
from pathlib import Path
import argparse,subprocess,sys
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dist',default='dist');p.add_argument('--work',default='build');a=p.parse_args()
root=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,'-m','PyInstaller','--onefile','--windowed','--noupx','--name','ForzaPort','--distpath',str(Path(a.dist).resolve()),'--workpath',str(Path(a.work).resolve()),'--specpath',str(Path(a.work).resolve()),str(root/'app/desktop.py')],check=True)

# Ship the notices with the exact executable build.
import shutil,importlib.metadata
out=Path(a.dist).resolve();licenses=out/'licenses';licenses.mkdir(exist_ok=True)
shutil.copy2(Path(sys.base_prefix)/'LICENSE.txt',licenses/'Python.txt')
for name in ['Tcl.txt','Tk.txt']:shutil.copy2(root/'scripts/licenses'/name,licenses/name)
dist=importlib.metadata.distribution('pyinstaller')
notice=next(f for f in dist.files if str(f).endswith('licenses/COPYING.txt'))
shutil.copy2(dist.locate_file(notice),licenses/'PyInstaller.txt')
shutil.copy2(root/'CREDITS.md',out/'CREDITS.md')
(out/'README.txt').write_text('ForzaPort desktop preview\n\nDouble-click ForzaPort.exe. Python is included.\nRoster modes are previews; the UI does not yet build conversions.\nExisting sealed single-car packages can be verified, installed and undone.\nUse a dedicated test copy and keep receipts/backups. This preview is unsigned.\n\nhttps://github.com/Zenon0707/ForzaPort\n',encoding='utf-8')
