"""Retarget bounded native constant-position curves; preserve orientation and duration."""
from process_runner import run_process
from pathlib import Path
import ctypes,struct,zlib,json,subprocess,base64,math

def patch_positions(sections,tracks,positions):
    result=[bytearray(s) for s in sections];writes={};unsupported=[]
    for track in tracks:
        name=track['Name']
        if name not in positions:continue
        curve=track.get('PositionCurve') or {}
        if curve.get('IsIdentity'):continue
        if curve.get('FormatName')!='D3Constant32f' or not curve.get('IsConstant'):
            unsupported.append(name);continue
        sec,at=curve['SourceControlsSection'],curve['SourceControlsOffset'];values=positions[name]
        if len(values)!=3 or not all(math.isfinite(x) for x in values):raise ValueError('Invalid target position')
        if not isinstance(sec,int) or not 0<=sec<len(result) or not isinstance(at,int) or at<0 or at>len(result[sec])-12:raise ValueError('Invalid typed curve bounds')
        old=struct.unpack_from('<3f',result[sec],at)
        if len(curve['Controls'])!=3 or any(abs(a-b)>1e-5 for a,b in zip(old,curve['Controls'])):raise ValueError('Typed curve does not match source')
        data=struct.pack('<3f',*values)
        if (sec,at) in writes and writes[sec,at]!=data:raise ValueError('Conflicting curve targets')
        if any(s==sec and at<o+12 and o<at+12 and o!=at for s,o in writes):raise ValueError('Overlapping curves')
        writes[sec,at]=data
    for (sec,at),data in writes.items():result[sec][at:at+12]=data
    return result,len(writes),unsupported

def stage(source,plan_path,dll_path,destination,tool):
    source,destination=Path(source),Path(destination)
    if destination.exists():raise FileExistsError(destination)
    tracks_path=destination.with_suffix('.source-tracks.json');destination.parent.mkdir(parents=True,exist_ok=True)
    run_process(['dotnet',str(tool),'--motion-curve-audit',str(source),str(tracks_path)],check=True,capture_output=True)
    tracks=json.loads(tracks_path.read_text());plan=json.loads(Path(plan_path).read_text())
    if not isinstance(plan.get('motionTargets'),list):raise ValueError('Explicit motion targets required')
    positions={r['name']:struct.unpack_from('<3f',base64.b64decode(r['localBytes']),4) for r in plan['bones'] if r['localBytes'] and r['name'] in plan['motionTargets']}
    original=source.read_bytes();table,count=struct.unpack_from('<II',original,44);table+=32
    if not 1<=count<=64 or table>len(original)-count*44:raise ValueError('Invalid native section table')
    headers=[struct.unpack_from('<11I',original,table+i*44) for i in range(count)]
    dll=ctypes.CDLL(str(Path(dll_path).resolve()));fn=dll.GrannyDecompressData
    fn.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p];fn.restype=ctypes.c_int
    sections=[]
    for fmt,at,size,expanded,align,stop0,stop1,*rest in headers:
        if fmt not in (0,2) or at>len(original)-size or expanded>64*1024*1024:raise ValueError('Unsupported native clip section')
        raw=original[at:at+size]
        if fmt and expanded:
            src=ctypes.create_string_buffer(raw);dest=ctypes.create_string_buffer(expanded)
            if not fn(fmt,0,size,src,stop0,stop1,expanded,dest):raise ValueError('Native decompression failed')
            raw=dest.raw
        sections.append(raw)
    sections,changed,unsupported=patch_positions(sections,tracks,positions)
    if unsupported:raise ValueError('Nonconstant position curve requires explicit retarget: '+str(unsupported))
    result=bytearray(original)
    if changed:
        for i,raw in enumerate(sections):
            align=max(16,headers[i][4])
            if align>4096 or align&(align-1):raise ValueError('Invalid alignment')
            result.extend(bytes((-len(result))%align));at=len(result);result.extend(raw);struct.pack_into('<4I',result,table+i*44,0,at,len(raw),len(raw))
        struct.pack_into('<I',result,36,len(result));struct.pack_into('<I',result,40,zlib.crc32(result[104:]))
    destination.write_bytes(result);audit=destination.with_suffix('.tracks.json')
    run_process(['dotnet',str(tool),'--motion-curve-audit',str(destination),str(audit)],check=True,capture_output=True)
    after=json.loads(audit.read_text())
    if len(after)!=len(tracks):raise ValueError('Track inventory changed')
    for before,new in zip(tracks,after):
        if before['Name']!=new['Name'] or before['OrientationCurve']!=new['OrientationCurve'] or before['ScaleShearCurve']!=new['ScaleShearCurve']:raise ValueError('Unrelated animation channel changed')
        curve=before.get('PositionCurve') or {}
        if before['Name'] in positions and curve.get('FormatName')=='D3Constant32f':
            if any(abs(a-b)>1e-5 for a,b in zip(positions[before['Name']],new['PositionCurve']['Controls'])):raise ValueError('Curve target reparse differs')
    return dict(changedConstantPositions=changed,tracks=len(tracks),status='NATIVE_CURVES_RETARGETED_RUNTIME_UNPROVEN')
