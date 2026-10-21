"""Run Python backend modules in source or a frozen desktop executable."""
from process_runner import run_process
from pathlib import Path
import sys,subprocess,tempfile,os
MODULES={'portable_import','batch_build','convert_car','native_clone','registration','forza_port','install_package','archive_inspect','fh5_preview','export_package'}

def command(module,args,log=None):
    if module not in MODULES:raise ValueError('Unknown worker module')
    if getattr(sys,'frozen',False):
        if log is None:raise ValueError('Windowed workers require a log path')
        return [sys.executable,'--worker',module,'--worker-log',str(log),*map(str,args)]
    return [sys.executable,str(Path(__file__).with_name(module+'.py')),*map(str,args)]

def run(module,args,check=False,capture_output=False,text=True,**kwargs):
    log=None
    if getattr(sys,'frozen',False):
        fd,name=tempfile.mkstemp(prefix='forzaport-worker-',suffix='.log');os.close(fd);log=Path(name)
    try:
        result=run_process(command(module,args,log),capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0,**kwargs)
        output=log.read_text(encoding='utf-8') if log else result.stdout
        result=subprocess.CompletedProcess(result.args,result.returncode,output,result.stderr)
        if not capture_output:
            if result.stdout:print(result.stdout)
            if result.stderr:print(result.stderr,file=sys.stderr)
        if check:result.check_returncode()
        return result
    finally:
        if log:log.unlink(missing_ok=True)

def dispatch(argv):
    import runpy,contextlib,traceback
    module=argv[0]
    if module not in MODULES:raise ValueError('Unknown desktop worker')
    marker=argv.index('--worker-log');log=Path(argv[marker+1]);args=argv[1:marker]+argv[marker+2:]
    with log.open('w',encoding='utf-8') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
        sys.argv=[module,*args]
        try:runpy.run_module(module,run_name='__main__')
        except SystemExit:raise
        except Exception:traceback.print_exc();raise SystemExit(1)
