"""Stage source livery masks in native texture format; no installation or UV-fidelity claim."""
from process_runner import run_process
from pathlib import Path
import argparse,json,subprocess,zipfile,shutil,hashlib

def build(source,native,out,tool,runtime):
 if out.exists():raise FileExistsError('Fresh output required')
 with zipfile.ZipFile(source) as z,zipfile.ZipFile(native) as n:
  entries=[e for e in z.namelist() if e.lower().startswith('liverymasks/') and e.lower().endswith('.swatchbin')]
  native_entries={e.lower():e for e in n.namelist()}
  if not entries:raise ValueError('Source livery masks missing')
  templates={e:native_entries.get(e.lower()) or native_entries.get(e.lower().replace('/glass_','/')) for e in entries}
  missing=[e for e in entries if not templates[e]]
  if missing:raise ValueError('Native mask templates missing: '+str(missing))
  definition=z.read('LiveryMasks/Masks.xml')
 out.mkdir(parents=True);rows=[]
 for i,entry in enumerate(entries):
  dest=out/'checks'/str(i)
  run_process(['dotnet',str(tool),'--texture-resize',str(native),str(source),str(dest),str(runtime),templates[entry],entry],check=True,capture_output=True)
  proof=json.loads((dest/'validation.json').read_text())
  if not all(r['roundtripExact'] for r in proof['rows']):raise ValueError('Mask texture roundtrip failed')
  target=out/'assets'/entry;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dest/'converted.swatchbin',target)
  rows.append(dict(entry=entry,nativeTemplate=templates[entry],width=proof['width'],height=proof['height'],sha256=hashlib.sha256(target.read_bytes()).hexdigest(),roundtripExact=True))
 (out/'assets/LiveryMasks/Masks.xml').write_bytes(definition)
 report=dict(status='STAGED_NOT_INSTALLED_PROJECTION_UNVERIFIED',masks=rows,limits=['Source mask layout retained; FH2 projector and paint UV compatibility not yet verified','Does not repair dirt UVs or redefine paintable groups','No live game writes'])
 (out/'report.json').write_text(json.dumps(report,indent=2));return report

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ('source','native','output','tool','runtime'):p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();r=build(a.source,a.native,a.output,a.tool,a.runtime);print('Staged '+str(len(r['masks']))+' masks; projection remains unverified')
