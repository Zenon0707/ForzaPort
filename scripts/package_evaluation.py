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
    for name in ('LICENSE','SOURCE.zip','PROVENANCE.json'):
        if not (runtime/name).is_file():raise ValueError('Official runtime provenance/source missing: '+name)
        shutil.copy2(runtime/name,output/'Runtime'/name)
    # Source checkpoint is included with the GPL runtime and also preserves the app implementation.
    source=output/'ForzaPort-Source.zip'
    subprocess.run(['git','archive','--format=zip','HEAD','-o',str(source.resolve())],cwd=repo,check=True)
    for name in ('all-synthetic-tests-final.json','latest-targeted.log','gui-startup.json','environment-comparison.json','locale-comparison.json','current-locale-guards.json','active-manifest-locale-audit.json'):
        if (evidence/name).is_file():shutil.copy2(evidence/name,output/'Evidence'/name)
    for name in ('CONSOLIDATION_REPORT_2026-10-22.md','CODEBASE_MAP.md','CONVERSION_CAPABILITY_MATRIX.md'):
        shutil.copy2(repo/'docs'/name,output/'Evidence'/name)
    (output/'START-HERE.txt').write_text('''FORZAPORT 0.10.2 EVALUATION — generic converter checkpoint

Open App/ForzaPort.exe. Python is included; install .NET 8 x64 separately.
Select your exact Azimuth 0.9.10 folder in Settings (0.9.9 is unsupported).
Runtime/INI preparation is offered automatically before Convert or Add Car.
Standard runtime is official Extra Options 0.2.98, with guarded upgrade/undo.
Choose a car ZIP, Convert archive, review coverage, then Export ZIP or Add to game.
The app detects colocated ModelProbe, TextureRuntime and SourceResources.
No previous installed car, per-car wheel cache or manual repair script is required by the normal pipeline.
Never replace azimuth.exe or data/bin/azimuth-tls.dll using files from another game directory.

THIS LOCAL FOLDER CONTAINS OWNER-SUPPLIED THIRD-PARTY/GAME RESOURCES.
Do not send this entire folder. The sibling Tester-App ZIP deliberately excludes ModelProbe,
native vendor conversion DLLs, source database/materials, private reports and user setup.
Testers must supply the matching external dependencies into the named folders themselves.
Their redistribution rights remain unresolved; an NDA is not licence clearance.

Evidence: synthetic tests and GUI startup only; all real conversions/installations are user GUI tests.
Read Evidence/CONSOLIDATION_REPORT_2026-10-22.md for repair provenance and exact gaps.
GAMEPLAY IS NOT CERTIFIED. Manifest/routing/version checks are corrected; body selection,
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
Runtime/winmm.dll is official Extra Options 0.2.98; matching GPL source is in Runtime/SOURCE.zip.
Read App/BUILD.json for executable provenance and Evidence/CONSOLIDATION_REPORT_2026-10-22.md for limitations.
''',encoding='utf-8')
    manifest=[]
    for p in sorted(output.rglob('*')):
        if p.is_file():manifest.append(dict(path=p.relative_to(output).as_posix(),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (output/'MANIFEST.json').write_text(json.dumps(dict(version='0.10.2-evaluation',files=manifest,gameplayVerified=False),indent=2))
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
                         'Use Azimuth 0.9.10; the GUI offers required runtime/config preparation before Convert or Add Car. '
                         'Evaluation only: gameplay acceptance remains outstanding.\n')
    return dict(localFolder=str(output.resolve()),testerZip=str(tester.resolve()),files=len(manifest),gameplayVerified=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('app','helper','runtime','textures','resources','evidence','output'):parser.add_argument('--'+name,type=Path,required=True)
    print(json.dumps(package(**vars(parser.parse_args())),indent=2))
