"""Stage Rock's BC7-alpha adaptation; never touch an installed vehicle."""
import hashlib
import json
from pathlib import Path
import shutil
from process_runner import run_process


def stage(source, own, output, tool, runtime):
    own, output, tool = Path(own), Path(output), Path(tool)
    candidates = [Path(runtime)/'xg.dll', tool.parent/'xg.dll']
    dll = next((p for p in candidates if p.is_file()), None)
    if dll is None:
        report = dict(status='UNSUPPORTED_AO_DEPENDENCY', bindings=[], textures=[],
                      limitations=['Supply native Xbox One PC xg.dll in TextureRuntime; Azimuth adapter xg.dll is not compatible. AO was not adapted.'])
        output.mkdir(parents=True, exist_ok=False)
        (output/'report.json').write_text(json.dumps(report, indent=2))
        return report
    caps = json.loads(run_process(['dotnet', str(tool), '--conversion-capabilities'],
                                 capture_output=True, text=True, check=True).stdout)
    if not caps.get('sourceAoAlpha'):
        raise ValueError('Source AO requires the matching updated ModelProbe helper')
    run_process(['dotnet', str(tool), '--stage-source-ao', str(source), str(own), str(output)], check=True)
    plan = json.loads((output/'plan.json').read_text())
    from ao_texture import convert
    from rock_ao import load_xg
    native = load_xg(dll)
    rows = []
    for job in plan['textures']:
        target = output/'converted'/job['target']
        target.parent.mkdir(parents=True, exist_ok=True)
        width, height, mips = convert(job['input'], target, native, verify=True,
                                     output_format='swatchbin', pixel_format='r8',
                                     texture_guid=hashlib.sha256(job['source'].encode()).hexdigest()[:32])
        rows.append(dict(source=job['source'], target=job['target'], width=width,
                         height=height, mips=mips, tileRoundtripVerified=True,
                         sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
    # Only publish scene references after all texture conversions have succeeded.
    for job in plan['textures']:
        target = own/job['target']; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output/'converted'/job['target'], target)
    if rows:
        scene = Path(plan['scene']); shutil.copy2(scene, own/scene.name)
    report = dict(status='SOURCE_AO_STAGED_RUNTIME_UNPROVEN' if rows else 'NO_SUPPORTED_SOURCE_AO',
                  textures=rows, bindings=plan['bindings'], unsupported=plan['unsupported'],
                  limitations=['BC7 alpha adapted to R8; existing BC4/R8 scalar AO retained without recompression. No AO rebake or bent-normal shader port.',
                               'Emitted textures pass native tiling roundtrip verification; UV sampling, shader appearance and kit transitions require gameplay testing.',
                               'Conditional AO selectors and unavailable external/library maps remain unsupported.'])
    (output/'report.json').write_text(json.dumps(report, indent=2))
    return report
