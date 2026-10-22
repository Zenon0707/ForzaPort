"""Translate native driver Hips animation controls to an explicit source seat bone.

Camera/locator files and limb rotation curves are never used as alignment proof.
Unsupported layouts are reported before any staged car clip is replaced.
"""
import base64
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import struct
import zipfile
import zlib
from process_runner import run_process

STATUS='SOURCE_HIPS_RETARGETED_RUNTIME_UNPROVEN'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def patch_controls(sections,plan):
    section=plan['section'];offset=plan['offset']
    original=base64.b64decode(plan['originalBytes'],validate=True);replacement=base64.b64decode(plan['replacementBytes'],validate=True)
    if not isinstance(section,int) or not 0<=section<len(sections) or not isinstance(offset,int) or offset<0:raise ValueError('Invalid driver curve location')
    if not original or len(original)!=len(replacement) or len(original)%12 or offset>len(sections[section])-len(original):raise ValueError('Invalid driver position controls')
    if sections[section][offset:offset+len(original)]!=original:raise ValueError('Typed driver controls do not match original bytes')
    import math
    if not all(math.isfinite(v) for v in struct.unpack('<'+'f'*(len(replacement)//4),replacement)):raise ValueError('Nonfinite driver replacement')
    result=list(sections);part=bytearray(result[section]);part[offset:offset+len(original)]=replacement;result[section]=bytes(part)
    return result

def patch_clip(source,plan_path,dll_path,destination,tool):
    source,destination=Path(source),Path(destination);original=source.read_bytes();plan=json.loads(Path(plan_path).read_text())
    if sha(source)!=plan['inputSHA256']:raise ValueError('Driver clip changed since plan')
    if destination.exists():raise FileExistsError(destination)
    if len(original)<104:raise ValueError('Truncated driver animation')
    table,count=struct.unpack_from('<II',original,44);table+=32
    if not 1<=count<=64 or table>len(original)-count*44:raise ValueError('Invalid driver section table')
    headers=[struct.unpack_from('<11I',original,table+i*44) for i in range(count)];sections=[]
    dll=ctypes.CDLL(str(Path(dll_path).resolve()));fn=dll.GrannyDecompressData
    fn.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p];fn.restype=ctypes.c_int
    for fmt,at,size,expanded,align,stop0,stop1,*_ in headers:
        if at>len(original)-size or expanded>256*1024*1024:raise ValueError('Invalid driver section bounds')
        data=original[at:at+size]
        if fmt and expanded:
            src=ctypes.create_string_buffer(data);dst=ctypes.create_string_buffer(expanded)
            if not fn(fmt,0,size,src,stop0,stop1,expanded,dst):raise ValueError('Driver animation decompression failed')
            data=dst.raw
        sections.append(data)
    sections=patch_controls(sections,plan);result=bytearray(original)
    for i,data in enumerate(sections):
        align=max(16,headers[i][4])
        if align>4096 or align&(align-1):raise ValueError('Invalid driver section alignment')
        result.extend(bytes((-len(result))%align));at=len(result);result.extend(data);struct.pack_into('<4I',result,table+i*44,0,at,len(data),len(data))
    struct.pack_into('<I',result,36,len(result));struct.pack_into('<I',result,40,zlib.crc32(result[104:]));destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(result)
    try:run_process(['dotnet',str(tool),'--validate-driver-clip',str(source),str(destination),str(plan_path)],check=True,capture_output=True,timeout=30)
    except BaseException:destination.unlink(missing_ok=True);raise
    if sha(source)!=plan['inputSHA256']:raise ValueError('Source driver clip modified')
    return dict(positionControls=len(plan['controls'])//3,sourceSHA256=sha(source),outputSHA256=sha(destination),unrelatedTracksPreserved=True)

def stage(source,native,own,output,tool):
    source,native,own,output,tool=map(Path,(source,native,own,output,tool))
    if output.exists():raise FileExistsError(output)
    output.mkdir(parents=True);clips=sorted(p for p in own.rglob('*.gr2') if '/drivers/' in '/'+p.relative_to(own).as_posix().lower())
    report=dict(status='UNSUPPORTED_DRIVER_LAYOUT',rootRetargeted=False,aligned=False,sourceAccurate=False,runtimeVerified=False,clips=[],unsupported=[],
                limitations=['Unit-scale Hips translation only; native pelvis orientation/limb/gearshift gestures retained',
                             'Source hand IK, arbitrary body orientations/scales and runtime seating fit are not established'])
    references=[p for p in clips if p.name.casefold()=='idle.gr2']
    if len(references)!=1:
        report['reason']='Unique native idle Hips reference missing'
        (output/'report.json').write_text(json.dumps(report,indent=2));return report
    dll=tool.with_name('granny2_x64.dll')
    if not dll.is_file():raise ValueError('Driver root retargeting requires granny2_x64.dll beside ModelProbe')
    with zipfile.ZipFile(native) as archive:
        native_files={n.casefold():n for n in archive.namelist()}
        for clip in clips:
            relative=clip.relative_to(own).as_posix();entry=native_files.get(relative.casefold())
            if entry is None or archive.read(entry)!=clip.read_bytes():raise ValueError('Driver pass requires fresh native clips, not previously repaired output: '+relative)
    for index,clip in enumerate(clips):
        relative=clip.relative_to(own).as_posix();plan=output/(str(index)+'.plan.json')
        result=run_process(['dotnet',str(tool),'--driver-alignment-plan',str(source),str(references[0]),str(clip),str(plan)],capture_output=True,timeout=30)
        if result.returncode:
            detail=(result.stderr or result.stdout or 'Unsupported source driver/curve layout').splitlines()
            report['unsupported'].append(dict(path=relative,reason=detail[0][:450] if detail else 'Unsupported'))
            continue
        evidence=patch_clip(clip,plan,dll,output/'clips'/relative,tool);p=json.loads(plan.read_text())
        report['clips'].append(dict(path=relative,**evidence));report.update(sourceAnchor=p['sourceAnchor'],sourcePosition=p['sourcePosition'],sourceSteering=p['sourceSteering'],nativeReference=p['nativeReference'],translation=p['translation'],sourceHandAnchors=p['sourceHandAnchors'])
    # A pose left at the donor origin can make the driver jump during shifting.
    # Publish only a complete native driver clip set, including optional gestures.
    required={'idle.gr2','leftrightturn.gr2'};converted={Path(r['path']).name.casefold() for r in report['clips']}
    report['clipInventory']=[p.relative_to(own).as_posix() for p in clips]
    if not required<=converted or report['unsupported'] or len(report['clips'])!=len(clips):
        report['reason']='Complete driver clip set cannot be retargeted; native pose set retained without partial replacement'
        report['clips']=[]
    else:
        originals={row['path']:(own/row['path']).read_bytes() for row in report['clips']}
        try:
            for row in report['clips']:shutil.copy2(output/'clips'/row['path'],own/row['path'])
        except BaseException:
            for relative,data in originals.items():(own/relative).write_bytes(data)
            raise
        report['completeNativeClipSetRetargeted']=True
        report.update(status=STATUS,rootRetargeted=True,handInteraction=dict(status='UNSUPPORTED_IK_RETARGET',nativeSteeringPreserved=True,reason='Limb and steering rotation curves preserved; source hand endpoints are evidence, not solved IK'))
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report

def audit(report,own):
    own=Path(own)
    if report.get('status')!=STATUS or not report.get('rootRetargeted') or report.get('aligned') or report.get('sourceAccurate') or report.get('runtimeVerified'):raise ValueError('Unproven driver placement claim')
    if report.get('sourceAnchor')!='anchor_butt' or not report.get('clips'):raise ValueError('Missing driver root evidence')
    before=report['nativeReference'];after=report['sourcePosition'];delta=report['translation']
    import math
    if len(before)!=3 or len(after)!=3 or len(delta)!=3 or not all(math.isfinite(v) for v in before+after+delta) or any(abs(b+d-a)>1e-5 for b,d,a in zip(before,delta,after)):raise ValueError('Driver root translation proof differs')
    if not {'idle.gr2','leftrightturn.gr2'}<={Path(r['path']).name.casefold() for r in report['clips']}:raise ValueError('Required driver animation evidence missing')
    if 'clipInventory' in report and (not report.get('completeNativeClipSetRetargeted') or report.get('unsupported') or set(report['clipInventory'])!={r['path'] for r in report['clips']}):raise ValueError('Incomplete driver animation set')
    for row in report['clips']:
        path=Path(row['path'])
        if path.is_absolute() or '..' in path.parts or not (own/path).resolve().is_relative_to(own.resolve()):raise ValueError('Unsafe driver evidence path')
        if not row.get('unrelatedTracksPreserved') or sha(own/path)!=row['outputSHA256']:raise ValueError('Driver retarget output differs')
