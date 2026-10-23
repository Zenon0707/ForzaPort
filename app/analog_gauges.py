"""Publish a verified generic native analogue-controller adaptation in staging."""
import json,shutil
from pathlib import Path
from process_runner import run_process

def stage(source,native,own,output,tool,command='--stage-gauge-controllers'):
    source,native,own,output,tool=map(Path,(source,native,own,output,tool))
    run_process(['dotnet',str(tool),command,str(source),str(native),str(own),str(output)],check=True,capture_output=True)
    report=json.loads((output/'report.json').read_text());paths=[]
    for relative in report['files']:
        p=Path(relative)
        if p.is_absolute() or '..' in p.parts or not (own/p).resolve().is_relative_to(own.resolve()) or not (output/'files'/p).is_file():raise ValueError('Unsafe/incomplete analogue gauge payload')
        paths.append(p)
    scenes=[p for p in paths if p.suffix.casefold()=='.carbin']
    if command=='--stage-gauge-controllers' and report.get('bindings') and (len(scenes)!=1 or not (own/scenes[0]).is_file()):raise ValueError('Analogue mapping lacks the existing native scene')
    if not report.get('bindings') and paths:raise ValueError('Unbound analogue payload refused')
    originals={p:(own/p).read_bytes() if (own/p).is_file() else None for p in paths}
    try:
        # Write scene last so all its referenced models exist before publication.
        for p in sorted(paths,key=lambda p:p.suffix.casefold()=='.carbin'):
            (own/p).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(output/'files'/p,own/p)
    except BaseException:
        for p,data in originals.items():
            if data is None:(own/p).unlink(missing_ok=True)
            else:(own/p).write_bytes(data)
        raise
    report.update(sourceAccurate=False,runtimeVerified=False)
    (output/'report.json').write_text(json.dumps(report,indent=2));return report
