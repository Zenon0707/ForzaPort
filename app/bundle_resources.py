"""Discover colocated user-supplied resources, without embedding developer paths."""
from pathlib import Path


def discover(application):
    app = Path(application).resolve().parent
    result = {}
    for root in (app / 'Dependencies', app, app.parent / 'Dependencies', app.parent):
        for key, relative in [('tool','ModelProbe/ModelProbe.dll'),
                              ('runtime','TextureRuntime'),
                              ('database','SourceResources/gamedbRC.decrypted.sqlite'),
                              ('materials','SourceResources/Materials.zip')]:
            path = root / relative
            if key in result:
                continue
            if key == 'runtime':
                valid = all((path / n).is_file() for n in ('xg_x.dll','kernelx.dll'))
            else:
                valid = path.is_file()
            if valid:
                result[key] = str(path)
    return result
