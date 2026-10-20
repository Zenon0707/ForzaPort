"""Run backend helpers without creating Windows console windows."""
import os,subprocess,sys

def emit(value,stream):
    if value:print(value.decode(errors='replace') if isinstance(value,bytes) else value,file=stream,end='' if value.endswith(b'\n' if isinstance(value,bytes) else '\n') else '\n')

def run_process(args,**kwargs):
    if os.name=='nt':kwargs['creationflags']=kwargs.get('creationflags',0)|subprocess.CREATE_NO_WINDOW
    own_capture='capture_output' not in kwargs and 'stdout' not in kwargs and 'stderr' not in kwargs
    if own_capture:kwargs['capture_output']=True
    kwargs.setdefault('text',True)
    try:result=subprocess.run(args,**kwargs)
    except subprocess.CalledProcessError as error:
        emit(error.stdout,sys.stdout);emit(error.stderr,sys.stderr);raise
    if own_capture:emit(result.stdout,sys.stdout);emit(result.stderr,sys.stderr)
    return result
