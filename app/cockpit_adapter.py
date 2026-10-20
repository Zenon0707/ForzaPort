"""Add source high-detail cockpit variants inside staging, preserving exterior model files."""
from pathlib import Path
import json,shutil
from process_runner import run_process

def stage(own,output,tool):
 own,output=Path(own),Path(output)
 run_process(['dotnet',str(tool),'--cockpit-detail',str(own),str(output)],check=True,capture_output=True)
 report=json.loads((output/'cockpit-report.json').read_text(encoding='utf-8'))
 for p in output.rglob('*'):
  if p.is_file() and p.suffix.lower() in ('.modelbin','.carbin'):
   dest=own/p.relative_to(output);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
 return report
