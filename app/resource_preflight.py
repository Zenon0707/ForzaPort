"""Check prepared local conversion tools before starting an expensive job."""
import json
from pathlib import Path
import shutil
import sqlite3
import zipfile
from contextlib import closing
from process_runner import run_process


def check(tool, runtime=None, source_cabin=True):
    tool = Path(tool)
    if not tool.is_file():
        raise ValueError('Select the prepared ModelProbe DLL in Settings')
    dotnet = shutil.which('dotnet')
    if not dotnet:
        raise ValueError('Install the .NET 8 runtime, then check setup again')
    runtimes = run_process([dotnet, '--list-runtimes'], capture_output=True, text=True,
                          check=True, timeout=15).stdout
    if not any(line.startswith('Microsoft.NETCore.App 8.') for line in runtimes.splitlines()):
        raise ValueError('The prepared converter requires the .NET 8 runtime')
    probe = run_process([dotnet, str(tool), '--conversion-capabilities'], capture_output=True,
                        text=True, timeout=15)
    if probe.returncode:
        raise ValueError('Prepared ModelProbe could not start. Supply its complete matching folder, including runtimeconfig/deps JSON and managed dependencies, and .NET 8 x64.')
    try:
        caps = json.loads(probe.stdout) if probe.returncode == 0 else {}
    except ValueError:
        caps = {}
    if caps.get('schemaVersion') != 1 or not caps.get('automaticParts') or not caps.get('sourceStockWheels'):
        raise ValueError('ModelProbe is too old for this app; select the matching prepared helper')
    if not caps.get('automaticLampMaterials'):raise ValueError('ModelProbe is too old for automatic lamp materials; use the matching helper')
    if not caps.get('completeVisualSelections'):raise ValueError('ModelProbe is too old for complete visual selections; use the matching Dependencies folder')
    if not caps.get('bodyKitGraph') or not caps.get('bodyKitStockAlias'):
        raise ValueError('ModelProbe is too old for automatic body kits; select the updated Dependencies folder')
    if not caps.get('nativeAnalogGauges') or not caps.get('nativeDigitalGauges'):raise ValueError('ModelProbe is too old for analogue telemetry; use the matching updated helper')
    if not caps.get('sourceAoAlpha') or not caps.get('sourceAoScalar'):
        raise ValueError('ModelProbe is too old for source AO adaptation; select the matching updated Dependencies folder')
    if not caps.get('sourceUvChannels') or not caps.get('sourceSurfaceParticipation'):
        raise ValueError('ModelProbe is too old for source UV/dirt mapping; select the matching updated Dependencies folder')
    if source_cabin and not caps.get('driverHipsTranslation'):
        raise ValueError('ModelProbe is too old for source driver retargeting; select the matching prepared helper')
    if source_cabin and not tool.with_name('granny2_x64.dll').is_file():
        raise ValueError('Source steering requires granny2_x64.dll beside the prepared ModelProbe DLL')
    if runtime is not None:
        missing = [n for n in ('xg_x.dll', 'kernelx.dll') if not (Path(runtime) / n).is_file()]
        if missing:
            raise ValueError('Texture runtime is incomplete: ' + ', '.join(missing))
    return dict(status='LOCAL_RESOURCES_READY', capabilities=caps,
                limits='Prepared tools checked; source compatibility and gameplay remain separate')

def check_setup(values):
    """Validate first-run paths read-only; never promise a car is compatible."""
    from roster_plan import locate,MOUNT
    if not values.get('game','').strip():raise ValueError('Choose your extracted FH2/Azimuth game folder in Settings')
    root=locate(values['game']);mount=root/MOUNT
    native=mount/'media/stripped/gamedbRC.slt'
    with closing(sqlite3.connect(native.as_uri()+'?mode=ro',uri=True)) as db:
        try:db.execute('SELECT Id,MediaName,Year FROM Data_Car LIMIT 1').fetchall()
        except sqlite3.Error as e:raise ValueError('Unsupported native FH2 vehicle database') from e
    if values.get('sourceGame','FH6')=='FH6':
        source=Path(values.get('database','')).expanduser()
        if not source.is_file():raise ValueError('Choose a readable, decrypted FH6 source database in Settings; an encrypted file is not sufficient')
        try:
            with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)) as db:db.execute('SELECT Id,MediaName FROM Data_Car LIMIT 1').fetchall()
        except sqlite3.Error as e:raise ValueError('Source database is not readable SQLite with Data_Car; complete decryption/deobfuscation first') from e
        materials=Path(values.get('materials',''))
        if not materials.is_file():raise ValueError('Choose your source game Cars/_library/Materials.zip in Settings')
        try:
            with zipfile.ZipFile(materials) as archive:
                if not any(n.lower().endswith('.materialbin') for n in archive.namelist()):raise ValueError('Source materials ZIP has no materialbin resources')
        except zipfile.BadZipFile as e:raise ValueError('Source materials must be a readable ZIP') from e
    if not values.get('runtime','').strip():raise ValueError('Choose your separately supplied texture runtime folder containing xg_x.dll and kernelx.dll')
    result=check(values.get('tool',''),values['runtime'])
    from game_runtime import check as check_game_runtime
    if values.get('experimentalSteering')=='1':
        from game_runtime import require_experimental as check_game_runtime
    from zip_manifest import check_shared_routes
    return result|dict(gameRoot=str(root),sourceResourcesChecked=True,gameRuntime=check_game_runtime(root),archiveRoutes=check_shared_routes(mount))
