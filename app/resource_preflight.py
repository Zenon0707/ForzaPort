"""Check prepared local conversion tools before starting an expensive job."""
import json
from pathlib import Path
import shutil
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
    try:
        caps = json.loads(probe.stdout) if probe.returncode == 0 else {}
    except ValueError:
        caps = {}
    if caps.get('schemaVersion') != 1 or not caps.get('automaticParts') or not caps.get('sourceStockWheels'):
        raise ValueError('ModelProbe is too old for this app; select the matching prepared helper')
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
