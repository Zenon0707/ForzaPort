"""Use the generic rigid/static-skin adapter for every source visual branch."""
from pathlib import Path

def convert(run,source_zip,native_zip,entry,output):
    output=Path(output)
    run('--automatic-part-probe',source_zip,native_zip,entry,output)
    model=output/Path(entry).name
    run('--verify-part-geometry',source_zip,entry,model,output/'geometry.json')
    return model
