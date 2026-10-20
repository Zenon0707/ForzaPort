"""Apply typed native skeleton bind plans in staging, preserving relocation tables.

Requires a separately supplied local Granny decompression DLL; none is distributed.
"""
from process_runner import run_process
from pathlib import Path
import base64,ctypes,struct,zlib,json,subprocess,hashlib

def patch_sections(sections,plan):
    result=[bytearray(s)for s in sections];ranges={};changed=0
    for row in plan['bones']:
        sec=row['section']
        if not isinstance(sec,int) or not 0<=sec<len(result):raise ValueError('Invalid bind section')
        for key,offset,size in [('localBytes','localOffset',68),('inverseBytes','inverseOffset',64)]:
            if not row[key]:continue
            data=base64.b64decode(row[key],validate=True);at=row[offset]
            if len(data)!=size or not isinstance(at,int) or at<0 or at>len(result[sec])-size:raise ValueError('Invalid typed bind range')
            if any(at<end and start<at+size for start,end in ranges.get(sec,[])):raise ValueError('Overlapping bind writes')
            ranges.setdefault(sec,[]).append((at,at+size));result[sec][at:at+size]=data;changed+=1
    if not changed:raise ValueError('Empty bind patch')
    return result,changed

def stage(source,plan_path,dll_path,destination,tool):
    source,destination=Path(source),Path(destination)
    if destination.exists():raise FileExistsError('Fresh bind output required')
    original=source.read_bytes();digest=hashlib.sha256(original).hexdigest()
    if len(original)<104:raise ValueError('Truncated native skeleton')
    table,count=struct.unpack_from('<II',original,44);table+=32
    if not 1<=count<=64 or table>len(original)-count*44:raise ValueError('Invalid section table')
    headers=[struct.unpack_from('<11I',original,table+i*44)for i in range(count)]
    dll=ctypes.CDLL(str(Path(dll_path).resolve()));fn=dll.GrannyDecompressData
    fn.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p];fn.restype=ctypes.c_int
    sections=[]
    for fmt,at,size,expanded,align,stop0,stop1,*rest in headers:
        if at>len(original)-size or expanded>256*1024*1024:raise ValueError('Invalid native section bounds')
        raw=original[at:at+size]
        if fmt and expanded:
            src=ctypes.create_string_buffer(raw);dest=ctypes.create_string_buffer(expanded)
            if not fn(fmt,0,size,src,stop0,stop1,expanded,dest):raise ValueError('Native section decompression failed')
            raw=dest.raw
        sections.append(raw)
    plan=json.loads(Path(plan_path).read_text());sections,changed=patch_sections(sections,plan);result=bytearray(original)
    for i,raw in enumerate(sections):
        align=max(16,headers[i][4])
        if align>4096 or align&(align-1):raise ValueError('Invalid section alignment')
        result.extend(bytes((-len(result))%align));at=len(result);result.extend(raw);struct.pack_into('<4I',result,table+i*44,0,at,len(raw),len(raw))
    struct.pack_into('<I',result,36,len(result));struct.pack_into('<I',result,40,zlib.crc32(result[104:]));destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(result)
    audit=destination.with_suffix('.validation.json');run_process(['dotnet',str(tool),'--granny-audit',str(destination),str(audit)],check=True)
    parsed=json.loads(audit.read_text())
    if not parsed['IsValid'] or len(parsed['Skeletons'])!=1:raise ValueError('Retargeted skeleton failed re-read')
    bones=parsed['Skeletons'][0]['Bones']
    if len(bones)!=len(plan['bones']):raise ValueError('Retarget changed bone count')
    error=0
    for expected,actual in zip(plan['bones'],bones):
        if expected['name']!=actual['Name']:raise ValueError('Retarget changed bone identities')
        error=max(error,max(abs(v-actual['WorldTransform'][f'M{i}{j}'])for v,(i,j) in zip(expected['world'],[(i,j)for i in range(1,5)for j in range(1,5)])))
    if error>1e-4:raise ValueError('Retargeted bind transforms differ')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError('Source skeleton changed during staging')
    return dict(status='STAGED_NATIVE_BIND_REPARSED_RUNTIME_UNPROVEN',changedTypedFields=changed,bones=len(bones),maximumWorldMatrixError=error,sourceSHA256=digest,outputSHA256=hashlib.sha256(result).hexdigest())
