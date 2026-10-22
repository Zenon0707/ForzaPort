"""Restore source scene dirt participation after scene assembly, before AO staging."""
import json
from pathlib import Path
import shutil
from process_runner import run_process


def stage(source, own, output, tool):
    own,output=Path(own),Path(output)
    run_process(['dotnet',str(tool),'--stage-surface-participation',str(source),str(own),str(output)],check=True)
    report=json.loads((output/'report.json').read_text())
    scenes=list(output.glob('*.carbin'))
    if len(scenes)!=1 or not (own/scenes[0].name).is_file():raise ValueError('Surface stage scene identity differs')
    shutil.copy2(scenes[0],own/scenes[0].name)
    return report
