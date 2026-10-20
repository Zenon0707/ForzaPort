"""Desktop-accessible FH5/FH6 archive trial, explicitly not an installable car."""
from process_runner import run_process
from pathlib import Path
import argparse,subprocess,json,zipfile,hashlib,struct

def main():
    p=argparse.ArgumentParser();p.add_argument('--source-game',choices=['FH5','FH6'],required=True)
    for key in ['archive','tool','output']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError('Use a new inspection folder')
    a.output.mkdir(parents=True);report=a.output/'models.json'
    result=run_process(['dotnet',str(a.tool),'--probe-source-models',a.source_game,str(a.archive),str(report),str(a.output/'models')],capture_output=True,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if not report.exists():raise RuntimeError(result.stderr or result.stdout or 'Model conversion did not produce a report')
    models=json.loads(report.read_text())
    animation_formats=set()
    with zipfile.ZipFile(a.archive) as z:
        names=z.namelist()
        for name in names:
            if not name.lower().endswith(('.gr2','.gsf')):continue
            raw=z.read(name)
            if len(raw)<104:continue
            table,count=struct.unpack_from('<II',raw,44);table+=32
            if 0<count<=64 and table<=len(raw)-44*count:
                animation_formats.update(struct.unpack_from('<I',raw,table+i*44)[0]for i in range(count))
    summary=dict(status='ARCHIVE_INSPECTED_NOT_INSTALLABLE' if not models['failures'] else 'ARCHIVE_INSPECTION_HAS_FAILURES',sourceGame=a.source_game,archive=a.archive.name,archiveSHA256=hashlib.sha256(a.archive.read_bytes()).hexdigest(),models=sum(n.lower().endswith('.modelbin')for n in names),animationClips=[n for n in names if n.lower().startswith('animations/') and n.lower().endswith('.gr2')],interiorModels=[n for n in names if '/interior/' in n.lower() and n.lower().endswith('.modelbin')],conversionFailures=models['failures'],animationCompressionFormats=sorted(animation_formats),animationDecodeStatus='NOT_VALIDATED_BITKNIT_ADAPTER_REQUIRED' if 4 in animation_formats else 'NOT_VALIDATED',limitations=['No source physics, performance or upgrade database inferred.','Animation and light compatibility are not established by model conversion.','No game files changed, registered, installed or launched.'])
    (a.output/'inspection.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
    return 0 if not models['failures'] else 1
if __name__=='__main__':raise SystemExit(main())
