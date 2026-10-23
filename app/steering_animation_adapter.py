"""Stage native steering at the source pivot, including explicitly frozen skinned wheels."""
from pathlib import Path
import json,shutil,zipfile
from process_runner import run_process
from granny_bind_adapter import stage as bind

def source_wheel_path(own,entry):
 relative=entry.replace('\\','/')
 if relative.startswith('/') or any(p in ('..','') or ':' in p for p in relative.split('/')):raise ValueError('Unsafe source wheel path')
 return Path(own)/'source_shell'/relative


def stage(source,native,own,output,tool):
 source,native,own,output,tool=map(Path,(source,native,own,output,tool));media=next(own.glob('*.carbin')).stem
 if output.exists():raise FileExistsError(output)
 with zipfile.ZipFile(source) as z:entries=[n for n in z.namelist() if n.lower().endswith('/steeringwheel_a.modelbin')]
 if not entries:return dict(status='UNIMPLEMENTED',reason='No standalone source steering-wheel model')
 if len(entries)!=1:raise ValueError('Ambiguous source steering wheel')
 dll=tool.with_name('granny2_x64.dll')
 if not dll.is_file():raise ValueError('Native steering requires granny2_x64.dll beside ModelProbe')
 output.mkdir(parents=True);wheel=source_wheel_path(own,entries[0]);missing=not wheel.is_file();input_wheel=wheel
 if missing:
  probe=output/'source-wheel';run_process(['dotnet',str(tool),'--skin-bindpose-probe',str(source),str(native),entries[0],str(probe)],check=True,capture_output=True);input_wheel=probe/Path(entries[0].replace('\\','/')).name
 flat=own/'scene'/(media+'_skeleton.modelbin');granny=own/'scene'/(media+'_skeleton.gr2');binding=output/'binding'
 run_process(['dotnet',str(tool),'--steering-recovery',str(source),str(input_wheel),str(flat),str(granny),str(binding)],check=True,capture_output=True)
 proof=bind(granny,binding/'bind-plan.json',dll,output/'skeleton.gr2',tool)
 wheel.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(binding/'steeringwheel_a.modelbin',wheel)
 for name in [media,native.stem]:
  for suffix,p in [('.modelbin',binding/'skeleton.modelbin'),('.gr2',output/'skeleton.gr2')]:
   dest=own/'scene'/(name+'_skeleton'+suffix)
   if not dest.is_file():raise ValueError('Native skeleton alias missing: '+str(dest))
   shutil.copy2(p,dest)
 if missing:
  scene=own/(media+'.carbin');temp=output/scene.name;run_process(['dotnet',str(tool),'--add-source-steering',str(scene),str(source),str(temp)],check=True,capture_output=True);shutil.copy2(temp,scene)
 # Populate newly declared variants and refresh an existing cockpit copy after retargeting.
 variant=own/'cockpit_detail'/wheel.relative_to(own)
 if missing or variant.is_file():
  variant.parent.mkdir(parents=True,exist_ok=True);run_process(['dotnet',str(tool),'--steering-cockpit',str(wheel),str(variant)],check=True,capture_output=True)
 report=json.loads((binding/'report.json').read_text());report.update(sourceEntry=entries[0],boundModel=str(wheel.relative_to(own)),nativeBind=proof,addedOmittedWheel=missing,status='PARTIAL_NATIVE_STEERING_RUNTIME_UNPROVEN');return report
