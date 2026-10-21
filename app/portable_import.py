"""Extract and add an integrity-checked portable car ZIP through the normal engine."""
import argparse
from pathlib import Path,PurePosixPath
import tempfile
import zipfile
from install_package import target_lock,run
import sys

def extract(archive,destination):
    destination=Path(destination);total=0;seen=set()
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist())>50000:raise ValueError('Package entry limit exceeded')
        for item in z.infolist():
            path=PurePosixPath(item.filename);name=item.filename.lower()
            if path.is_absolute() or '..' in path.parts or ':' in name or '\\' in name or name in seen:raise ValueError('Unsafe/duplicate package member')
            if (item.external_attr>>16)&0o170000==0o120000:raise ValueError('Package symlink refused')
            if not(name in ('package.json','payload.json','registration-delta.json') or name.startswith('files/')):raise ValueError('Unexpected portable package member')
            seen.add(name);total+=item.file_size
            if total>8*1024**3:raise ValueError('Uncompressed package size limit exceeded')
        for item in z.infolist():
            if item.is_dir():continue
            target=destination/item.filename;target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(item) as source,target.open('xb') as out:
                import shutil
                shutil.copyfileobj(source,out)
    if not (destination/'registration-delta.json').is_file():raise ValueError('ZIP is a legacy snapshot package; rebuild as an incremental package')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--test-root',type=Path,required=True);p.add_argument('--tool',type=Path,required=True);a=p.parse_args();root=a.test_root.resolve()
    with tempfile.TemporaryDirectory(prefix='_forzaport-package-',dir=root) as temp:
        extract(a.archive,Path(temp))
        sys.argv=['install_package','install','--package',temp,'--test-root',str(root),'--tool',str(a.tool)]
        # run() shares installer validation; this entry point owns the same target lock.
        with target_lock(root):run()
if __name__=='__main__':main()
