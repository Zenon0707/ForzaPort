from pathlib import Path
import struct,subprocess,json,sys
p=next(Path('inputs/fh2-test').glob('Anthem*/Mount/forza_durango_release_final.exe'));b=p.read_bytes();pe=struct.unpack_from('<I',b,60)[0];n=struct.unpack_from('<H',b,pe+6)[0];opt=struct.unpack_from('<H',b,pe+20)[0];ss=[]
for i in range(n):
 o=pe+24+opt+i*40;v,va,rs,ro=struct.unpack_from('<4I',b,o+8);ss.append((b[o:o+8].rstrip(b'\0').decode(),va,ro,rs))
frames=[]
for name,va,ro,rs in ss:
 if name=='.pdata':frames=[struct.unpack_from('<III',b,i)[:2] for i in range(ro,ro+rs-11,12)]
out=Path('outputs/day29-boost-retention');out.mkdir(exist_ok=True);fs=set();hits=[]
for value in [int(x,0) for x in sys.argv[1:]]:
 for name,va,ro,rs in ss:
  if name!='.text':continue
  pos=ro
  while True:
   pos=b.find(struct.pack('<I',value),pos,ro+rs)
   if pos<0:break
   rva=va+pos-ro;fn=next(((a,e) for a,e in frames if a<=rva<e),None)
   if fn:fs.add(fn);hits.append(dict(value=hex(value),rva=hex(rva),function=[hex(x) for x in fn]))
   pos+=4
for a,e in fs:
 if e-a>70000:continue
 r=subprocess.run(['J:/ROCm/6.4/bin/llvm-objdump.exe','-d',f'--start-address={0x140000000+a}',f'--stop-address={0x140000000+e}',str(p)],capture_output=True,text=True,check=True);(out/(hex(a)+'.txt')).write_text(r.stdout)
(out/('candidates-'+sys.argv[1]+'.json')).write_text(json.dumps(hits,indent=2));print(len(hits),'byte hits;',len(fs),'functions (not all semantic matches)')
