"""Curate one local evaluation folder and a dependency-excluding tester ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile


def package(app, helper, runtime, textures, resources, evidence, output):
    repo=Path(__file__).resolve().parents[1]
    app,helper,runtime,textures,resources,evidence,output=map(Path,(app,helper,runtime,textures,resources,evidence,output))
    if output.exists():raise FileExistsError(output)
    output.mkdir(parents=True)
    shutil.copytree(app,output/'App')
    for directory in ('ModelProbe','TextureRuntime','SourceResources','Runtime','Evidence'):(output/directory).mkdir()
    # Local dependencies are preserved for this owner's evaluation, not placed in the tester ZIP.
    for src in helper.iterdir():
        if src.is_dir() and src.name=='profiles':shutil.copytree(src,output/'ModelProbe/profiles')
        elif src.is_file() and src.suffix.lower() in ('.dll','.json'):shutil.copy2(src,output/'ModelProbe'/src.name)
    for name in ('xg_x.dll','kernelx.dll'):shutil.copy2(textures/name,output/'TextureRuntime'/name)
    for name in ('gamedbRC.decrypted.sqlite','Materials.zip'):shutil.copy2(resources/name,output/'SourceResources'/name)
    shutil.copy2(runtime/'winmm.dll',output/'Runtime/winmm.dll')
    shutil.copy2(repo/'runtime/extra-options/LICENSE',output/'Runtime/LICENSE')
    shutil.copy2(repo/'runtime/extra-options/FORZAPORT-NOTES.md',output/'Runtime/FORZAPORT-NOTES.md')
    # Source checkpoint is included with the GPL runtime and also preserves the app implementation.
    source=output/'ForzaPort-Source.zip'
    subprocess.run(['git','archive','--format=zip','HEAD','-o',str(source.resolve())],cwd=repo,check=True)
    for name in ('targeted-tests.log','runtime-isolated.json','porsche-validation.json','frozen-smoke.json','environment-comparison.json'):
        if (evidence/name).is_file():shutil.copy2(evidence/name,output/'Evidence'/name)
    for name in ('EVALUATION_0101.md','RC1_RUNTIME_GEOMETRY.md','RELEASE_CANDIDATE.md'):
        shutil.copy2(repo/'docs'/name,output/'Evidence'/name)
    (output/'START-HERE.txt').write_text('''FORZAPORT 0.10.1 EVALUATION — one current checkpoint

Open App/ForzaPort.exe. Python is included; install .NET 8 x64 separately.
Select your exact Azimuth 0.9.10 folder in Settings (0.9.9 is unsupported).
Click Prepare FH2 runtime, then Check conversion setup.
Choose an FH6 car ZIP, Build car, review coverage, then Export or Add Car.
The app detects colocated ModelProbe, TextureRuntime and SourceResources.
No previous installed car, per-car wheel cache or manual repair script is required by the normal pipeline.
Never replace azimuth.exe or data/bin/azimuth-tls.dll using files from another game directory.

THIS LOCAL FOLDER CONTAINS OWNER-SUPPLIED THIRD-PARTY/GAME RESOURCES.
Do not send this entire folder. The sibling Tester-App ZIP deliberately excludes ModelProbe,
native vendor conversion DLLs, source database/materials, private reports and user setup.
Testers must supply the matching external dependencies into the named folders themselves.
Their redistribution rights remain unresolved; an NDA is not licence clearance.

Evidence: 62 focused regressions; see Evidence for frozen-worker/conversion results.
GAMEPLAY IS NOT CERTIFIED. Missing runtime/version checks are corrected; body selection,
wheel deformation, complete materials/displays and controllers still need runtime acceptance.
No live game or saves were changed to create this package. Keep installation/undo receipts.
''',encoding='utf-8')
    (output/'EXTERNAL-DEPENDENCIES.txt').write_text('''Tester prerequisites:
- Exact Azimuth 0.9.10 and original vendor TLS helper, independently obtained.
- .NET 8 x64 runtime.
- Matching complete ModelProbe helper folder (managed dependencies, profiles, runtimeconfig/deps JSON).
- Separately supplied granny2_x64.dll beside ModelProbe.dll.
- Separately supplied xg_x.dll and kernelx.dll in TextureRuntime.
- Readable FH6 SQLite database and Cars/_library/Materials.zip in SourceResources.
- Your own source car ZIP. Source thumbnails are optional.
Runtime/winmm.dll is the pinned ForzaPort/Extra Options dependency; GPL source is in ForzaPort-Source.zip.
Read App/BUILD.json for executable provenance and Evidence/EVALUATION_0101.md for limitations.
''',encoding='utf-8')
    manifest=[]
    for p in sorted(output.rglob('*')):
        if p.is_file():manifest.append(dict(path=p.relative_to(output).as_posix(),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (output/'MANIFEST.json').write_text(json.dumps(dict(version='0.10.1-evaluation',files=manifest,gameplayVerified=False),indent=2))
    tester=output.with_name(output.name+'-Tester-App.zip')
    # Explicit distribution boundary. Do not include local test/game/vendor dependencies.
    with zipfile.ZipFile(tester,'x',zipfile.ZIP_DEFLATED) as archive:
        for p in sorted((output/'App').rglob('*')):
            if p.is_file():archive.write(p,p.relative_to(output))
        for p in sorted((output/'Runtime').rglob('*')):
            if p.is_file():archive.write(p,p.relative_to(output))
        for name in ('ForzaPort-Source.zip','EXTERNAL-DEPENDENCIES.txt'):
            archive.write(output/name,name)
        archive.writestr('START-HERE.txt','Open App/ForzaPort.exe. Supply the external resources listed in EXTERNAL-DEPENDENCIES.txt. '
                         'Use Azimuth 0.9.10; Prepare FH2 runtime and Check conversion setup before Add Car. '
                         'Evaluation only: gameplay acceptance remains outstanding.\n')
    return dict(localFolder=str(output.resolve()),testerZip=str(tester.resolve()),files=len(manifest),gameplayVerified=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('app','helper','runtime','textures','resources','evidence','output'):parser.add_argument('--'+name,type=Path,required=True)
    print(json.dumps(package(**vars(parser.parse_args())),indent=2))
