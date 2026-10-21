"""Local, hash-pinned reuse of explicitly verified converted source wheels.

The cache contains the user's assets, outside the repo and package payload. It is
keyed by the entire original source archive hash. No geometry is regenerated here.
"""
import hashlib,json,shutil
from pathlib import Path
from roster_plan import locate
from process_runner import run_process
from wheel_asset_reuse import validate,stage


def digest(path):
    value=hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):value.update(block)
    return value.hexdigest()


def cache_path(game,source):
    return locate(game)/"_forzaport-recipes"/"wheels"/digest(source)


def register(game,source,wheel,tool):
    source,wheel=map(Path,(source,wheel));folder=cache_path(game,source)
    if folder.exists():raise FileExistsError("Wheel recipe already exists; preserve its provenance")
    folder.mkdir(parents=True)
    # Interrupted registrations lack recipe.json and are refused on reuse.
    before=digest(wheel)
    audit=folder/"audit.json"
    run_process(["dotnet",str(tool),"--wheel-audit",str(wheel),str(audit)],check=True,capture_output=True)
    rows=json.loads(audit.read_text(encoding="utf-8"));proof=validate(rows,rows)
    shutil.copy2(wheel,folder/"wheel.modelbin")
    if digest(folder/"wheel.modelbin")!=before:raise ValueError("Wheel cache copy differs")
    if digest(source)!=folder.name:raise ValueError("Source archive changed during recipe registration")
    report=dict(schemaVersion=1,sourceArchiveSHA256=folder.name,wheelSHA256=before,
                provenance="Explicit user-confirmed converted wheel; imported by the operator",
                sourceMedia=source.stem,proof=proof)
    (folder/"recipe.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report



def apply(game,source,own,native,output,tool):
    own,native,output=map(Path,(own,native,output));folder=cache_path(game,source)
    if not folder.exists():return dict(status="DONOR_RETAINED",reason="No verified wheel recipe for this exact source archive")
    manifest=json.loads((folder/"recipe.json").read_text(encoding="utf-8"));wheel=folder/"wheel.modelbin"
    if manifest.get("schemaVersion")!=1 or manifest.get("sourceArchiveSHA256")!=folder.name or digest(wheel)!=manifest.get("wheelSHA256"):
        raise ValueError("Verified wheel cache hash/schema mismatch; refusing silent fallback")
    media=next(own.glob("*.carbin")).stem
    names={(name+ending).lower() for name in (media,native.stem) for ending in ("_wheelLF.modelbin","_wheel_LF.modelbin")}
    targets=sorted(p for p in own.rglob("*.modelbin") if p.name.lower() in names)
    if not targets:raise ValueError("Stock wheel target aliases missing")
    if any(p.read_bytes()!=targets[0].read_bytes() for p in targets[1:]):raise ValueError("Stock wheel target aliases disagree")
    proof=stage(wheel,targets[0],output/"wheel.modelbin",tool)
    for target in targets:shutil.copy2(output/"wheel.modelbin",target)
    proof.update(status="VERIFIED_SOURCE_WHEEL_REUSED_RUNTIME_UNPROVEN",aliases=len(targets),sourceArchiveSHA256=folder.name,files=[dict(path=p.relative_to(own).as_posix(),sha256=digest(p)) for p in targets])
    return proof
