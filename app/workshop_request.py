"""Validate desktop build requests separately from UI controls and process execution."""
from pathlib import Path
import re,sqlite3,zipfile
from contextlib import closing
from roster_plan import locate,MOUNT

def file(value,label):
    p=Path(value).expanduser().resolve()
    if not value or not p.is_file():raise ValueError('Choose '+label)
    return p

def prepare(values):
    archive=file(values.get('archive',''),'a source car ZIP');tool=file(values.get('tool',''),'the ModelProbe tool DLL')
    if archive.suffix.lower()!='.zip' or tool.suffix.lower()!='.dll':raise ValueError('Choose a car ZIP and a ModelProbe DLL')
    with zipfile.ZipFile(archive) as z:
        if not any(n.lower().endswith('.carbin')for n in z.namelist()):raise ValueError('ZIP contains no car scene')
    if not values.get('output'):raise ValueError('Choose a new output folder')
    output=Path(values['output']).expanduser().resolve()
    if output.exists():raise ValueError('Output must be a new folder; previous builds are preserved')
    if not output.parent.is_dir():raise ValueError('Output parent folder does not exist')
    source_game=values.get('sourceGame','FH6')
    if source_game not in ('FH5','FH6'):raise ValueError('Unsupported source game')
    if values.get('mode')=='inspect':
        return dict(module='archive_inspect',args=['--source-game',source_game,'--archive',str(archive),'--tool',str(tool),'--output',str(output)],output=str(output),package=None,summary='Inspect and convert archive models in staging. No car registration, playable package or installation.')
    if values.get('mode')!='build':raise ValueError('Choose inspection or package build')
    source=file(values.get('database',''),'a readable source database')
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('SELECT count(*) FROM Data_Car WHERE lower(MediaName)=lower(?)',(archive.stem,)).fetchone()[0]!=1:raise ValueError('Car archive does not match exactly one source database entry')
    if source_game!='FH6':raise ValueError('Playable FH5 package building is not yet supported. Use archive inspection; source physics cannot be inferred from the archive.')
    game=locate(values.get('game',''));name=values.get('name','').strip();media=values.get('media','').strip()
    if not name:raise ValueError('Enter the name to show in game')
    if not re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,63}',media):raise ValueError('Car identity must use 2–64 letters, digits or underscores and start with a letter')
    materials=file(values.get('materials',''),'the source materials ZIP');runtime=Path(values.get('runtime','')).expanduser().resolve()
    if not values.get('runtime') or not runtime.is_dir():raise ValueError('Choose the texture runtime folder')
    args=['--source-database',str(source),'--source-zip',str(archive),'--test-root',str(game),'--output',str(output),'--media-name',media,'--name',name,'--source-materials',str(materials),'--texture-runtime',str(runtime),'--tool',str(tool),'--all-supported']
    donor=values.get('donor')
    if donor is not None:args+=['--donor-id',str(int(donor))]
    if values.get('thumbnails'):args+=['--thumbnail-archive',str(file(values['thumbnails'],'the source thumbnail ZIP'))]
    return dict(module='convert_car',args=args,output=str(output),package=str(output/'package'),summary='Build supported FH6 features into a staged package. Missing features are reported. Installation is a separate step.')

def donors(game):
    root=locate(game)
    with closing(sqlite3.connect((root/MOUNT/'mediapc/stripped/gamedbRC.slt').as_uri()+'?mode=ro',uri=True)) as db:
        return [dict(id=r[0],year=r[1],media=r[2])for r in db.execute('SELECT Id,Year,MediaName FROM Data_Car ORDER BY MediaName')]
