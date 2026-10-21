"""Export one validated package without installation or changes to its contents."""
from pathlib import Path
import argparse,json,zipfile
from package_validation import validate

def export(package,destination):
    package=Path(package).resolve();destination=Path(destination).resolve()
    if destination.is_relative_to(package):raise ValueError('Export must be outside the package')
    if destination.exists():raise FileExistsError('Choose a new export ZIP; previous exports are preserved')
    result=validate(package)
    if json.loads((package/'package.json').read_text()).get('packageFormat')!='incremental-car-v1':raise ValueError('Legacy database-snapshot exports are disabled; rebuild as an incremental car package')
    members=[package/'package.json',package/'payload.json',*sorted((package/'files').rglob('*'))]
    if (package/'registration-delta.json').is_file():members.append(package/'registration-delta.json')
    if any(p.is_symlink() for p in members):raise ValueError('Package symlinks cannot be exported')
    created=False
    try:
        with destination.open('xb') as stream:
            created=True
            with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
                for p in members:
                    if p.is_file():z.write(p,p.relative_to(package).as_posix())
        with zipfile.ZipFile(destination) as z:
            if z.testzip():raise ValueError('Export CRC failed')
            if json.loads(z.read('payload.json'))!=json.loads((package/'payload.json').read_text()):raise ValueError('Export manifest differs')
    except Exception:
        if created:destination.unlink(missing_ok=True)
        raise
    return dict(status='EXPORTED_NOT_INSTALLED',destination=str(destination),validation=result)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',required=True);p.add_argument('--destination',required=True);a=p.parse_args();print(json.dumps(export(a.package,a.destination),indent=2))
