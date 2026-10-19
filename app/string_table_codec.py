"""Little-endian LSB2 additive localization adapter.
Format reference: https://arcanite24.github.io/pinyon-shift/game-files/#string-tables
Independently implemented; validates native names, table hashes and existing values.
"""
import struct

def hash16(name):
 v=0xffff
 for c in name.lower():
  v^=ord(c);v=((v<<7)|(v>>9))&0xffff
 return v

def read(data):
 if data[:4]!=b'LSB2' or struct.unpack_from('<II',data,12)!=(36,4):raise ValueError('Unsupported LSB2 header')
 starts=struct.unpack_from('<4I',data,20);chunks=[]
 for start in starts:
  size,count=struct.unpack_from('<II',data,start);chunk=data[start:start+size]
  if len(chunk)!=size:raise ValueError('Chunk bounds')
  chunks.append(chunk)
 if starts[-1]+len(chunks[-1])!=len(data):raise ValueError('Unexpected trailer')
 for i in range(3):
  if starts[i]+len(chunks[i])!=starts[i+1]:raise ValueError('Noncontiguous chunks')
 n=struct.unpack_from('<I',chunks[0],4)[0];entries=[struct.unpack_from('<HI',chunks[0],8+6*i) for i in range(n+1)];pool=chunks[0][8+6*(n+1):]
 if entries[-1][0]!=65535 or sorted(k for k,o in entries)!=[k for k,o in entries]:raise ValueError('Invalid directory')
 values={}
 for key,offset in entries[:-1]:
  pos=offset*2;end=pos
  while end+2<=len(pool) and pool[end:end+2]!=b'\0\0':end+=2
  if end+2>len(pool):raise ValueError('String bounds')
  values[key]=pool[pos:end].decode('utf-16le')
 nn=struct.unpack_from('<I',chunks[1],4)[0];records=[struct.unpack_from('<HHI',chunks[1],8+8*i) for i in range(nn)];namespool=chunks[1][8+8*nn:];names={}
 order=list(struct.unpack_from('<'+'H'*n,chunks[3],8))
 if nn!=n or len(chunks[3])!=8+2*n:raise ValueError('Mismatched table counts')
 for key,rank,off in records:
  name=namespool[off:namespool.index(0,off)].decode('ascii')
  if hash16(name)!=key:raise ValueError('Name hash disagreement')
  names[key]=name
 if set(order)!=set(values) or len({r[1] for r in records})!=n:raise ValueError('Invalid key order or duplicate name ranks')
 return {'chunks':chunks,'entries':entries,'pool':pool,'records':records,'namespool':namespool,'order':order,'values':values,'names':names}

def add(data,items):
 a=read(data);old_values=dict(a['values']);entries=list(a['entries'][:-1]);pool=bytearray(a['pool']);records=list(a['records']);namespool=bytearray(a['namespool']);order=list(a['order']);ids={}
 for name,value in items.items():
  key=hash16(name)
  if key==65535 or key in a['names'] or key in ids.values():raise ValueError('Localization hash collision')
  offset=len(pool)//2;pool.extend(value.encode('utf-16le')+b'\0\0');entries.append((key,offset));rank=max(r[1] for r in records)+1;records.append((key,rank,len(namespool)));namespool.extend(name.encode('ascii')+b'\0');order.append(key);ids[name]=key
 sentinel=len(pool)//2;pool.extend(b'\0\0');entries.sort();entries.append((65535,sentinel));records.sort()
 c0=struct.pack('<II',8+6*len(entries)+len(pool),len(entries)-1)+b''.join(struct.pack('<HI',*r) for r in entries)+pool
 c1=struct.pack('<II',8+8*len(records)+len(namespool),len(records))+b''.join(struct.pack('<HHI',*r) for r in records)+namespool
 c3=struct.pack('<II',8+2*len(order),len(order))+struct.pack('<'+'H'*len(order),*order)
 chunks=[c0,c1,a['chunks'][2],c3];header=bytearray(data[:36]);pos=36
 for i,c in enumerate(chunks):struct.pack_into('<I',header,20+4*i,pos);pos+=len(c)
 result=bytes(header)+b''.join(chunks);check=read(result)
 if any(check['values'][k]!=v for k,v in old_values.items()):raise ValueError('Existing localization changed')
 if set(check['values'])-set(old_values)!=set(ids.values()):raise ValueError('Unexpected entries')
 return result,ids


def replace_values(data,items):
 """Replace explicitly named existing strings, preserving all identities and other chunks."""
 a=read(data);lookup={name:key for key,name in a['names'].items()}
 if set(items)-set(lookup):raise ValueError('Unknown localization name')
 values=dict(a['values']);values.update({lookup[name]:value for name,value in items.items()});pool=bytearray();entries=[]
 for key,_ in a['entries'][:-1]:
  entries.append((key,len(pool)//2));pool.extend(values[key].encode('utf-16le')+b'\0\0')
 entries.append((65535,len(pool)//2));pool.extend(b'\0\0')
 chunk=struct.pack('<II',8+6*len(entries)+len(pool),len(entries)-1)+b''.join(struct.pack('<HI',*r) for r in entries)+pool
 chunks=[chunk,*a['chunks'][1:]];header=bytearray(data[:36]);pos=36
 for i,c in enumerate(chunks):struct.pack_into('<I',header,20+4*i,pos);pos+=len(c)
 result=bytes(header)+b''.join(chunks);check=read(result)
 if check['values']!=values or check['names']!=a['names'] or check['order']!=a['order'] or check['chunks'][1:]!=a['chunks'][1:]:raise ValueError('Localization identity changed')
 return result
