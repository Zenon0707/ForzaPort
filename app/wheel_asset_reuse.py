"""Reuse an explicitly selected, tested native-format wheel without geometry edits.

This is a staging repair, not a raw-source wheel converter. The caller must supply
an already converted wheel; compatibility checks cannot establish visual fidelity.
"""
import hashlib
import json
import math
from pathlib import Path
from process_runner import run_process

_ALLOWED = {"paint_matteblack.materialbin", "wheel_blur.materialbin", "backfacinggeo.materialbin"}

def validate(source, target):
    if not source or not target:
        raise ValueError("Empty wheel audit")
    source_bones = source[0]["bones"]
    target_bones = target[0]["bones"]
    def world(bones, index):
        # WheelAudit emits row-major affine 3x3 plus translation.
        def matrix(row):
            v=row["matrix"]
            if len(v)!=12 or not all(math.isfinite(x) for x in v):
                raise ValueError("Invalid wheel bone matrix")
            return [[*v[i*3:i*3+3],0] for i in range(3)]+[[*v[9:12],1]]
        value=[[float(i==j) for j in range(4)] for i in range(4)]
        seen=set()
        while index>=0:
            if index>=len(bones) or index in seen:
                raise ValueError("Invalid wheel hierarchy")
            seen.add(index); row=bones[index]; parent=matrix(row)
            value=[[sum(value[i][k]*parent[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
            index=row["ParentId"]
        return [x for row in value for x in row]
    if any(row["bones"]!=target_bones for row in target):
        raise ValueError("Inconsistent target wheel skeleton")
    checked=set()
    for draw in source:
        if draw["bones"]!=source_bones or draw["skinning"]!=0:
            raise ValueError("Skinned or inconsistent wheel skeleton")
        shader=(draw.get("shader") or "").replace("\\","/").lower()
        if not shader.startswith("game:/media/cars/_library/materials/") or shader.rsplit("/",1)[-1] not in _ALLOWED:
            raise ValueError("Wheel requires unverified material dependencies")
        used=draw["bone"]
        if used<0 or used>=len(source_bones):
            raise ValueError("Invalid wheel draw bone")
        name=source_bones[used]["Name"]
        matches=[i for i,b in enumerate(target_bones) if b["Name"]==name]
        if len(matches)!=1:
            raise ValueError("Wheel used bone has no unique target")
        if max(abs(a-b) for a,b in zip(world(source_bones,used),world(target_bones,matches[0])))>1e-6:
            raise ValueError("Wheel used bone transform differs")
        checked.add(name)
    return dict(draws=len(source),usedBones=sorted(checked),geometryEdited=False,
                limitations=["Explicit already converted wheel reuse; not an automatic source-wheel conversion",
                             "Tire dimensions, finish and motion require an in-game test"])

def stage(source, target, destination, tool):
    source,target,destination=map(Path,(source,target,destination))
    if destination.exists():
        raise FileExistsError(destination)
    original=source.read_bytes(); baseline=target.read_bytes()
    destination.parent.mkdir(parents=True,exist_ok=True)
    audits=[]
    for label,path in (("source",source),("target",target)):
        audit=destination.with_suffix("."+label+".json")
        run_process(["dotnet",str(tool),"--wheel-audit",str(path),str(audit)],check=True,capture_output=True)
        audits.append(json.loads(audit.read_text(encoding="utf-8")))
    result=validate(*audits)
    if source.read_bytes()!=original or target.read_bytes()!=baseline:
        raise ValueError("Wheel changed while staging")
    destination.write_bytes(original)
    result.update(status="STAGED_VERIFIED_WHEEL_REUSE_RUNTIME_UNPROVEN",
                  sourceSHA256=hashlib.sha256(original).hexdigest(),
                  targetBaselineSHA256=hashlib.sha256(baseline).hexdigest())
    destination.with_suffix(".reuse.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result
