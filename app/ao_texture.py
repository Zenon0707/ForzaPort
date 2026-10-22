"""Preserve native scalar AO encodings; use Rock's adapter only for BC7 alpha."""
import ctypes as C
from pathlib import Path
import struct
from rock_ao import convert as bc7_alpha, XGTexture, swatchbin_header


def scalar_levels(source):
    data=Path(source).read_bytes()
    if len(data)<148 or data[:4]!=b'DDS ' or data[84:88]!=b'DX10':raise ValueError('Complete DX10 AO DDS required')
    header=struct.unpack_from('<31I',data,4);fmt,dimension,misc,array,_=struct.unpack_from('<5I',data,128)
    if fmt not in (61,80):raise NotImplementedError('Scalar AO requires R8_UNORM or BC4_UNORM')
    if header[0]!=124 or header[18]!=32 or dimension!=3 or array!=1 or misc&4 or header[5]>1 or header[27]&0x200:raise ValueError('Invalid scalar AO layout')
    width,height,mips=header[3],header[2],header[6] or 1
    if not 1<=width<=16384 or not 1<=height<=16384 or not 1<=mips<=max(width,height).bit_length():raise ValueError('Invalid scalar AO dimensions/mips')
    at=148;levels=[]
    for i in range(mips):
        w,h=max(1,width>>i),max(1,height>>i)
        pitch=w if fmt==61 else ((w+3)//4)*8
        size=pitch*(h if fmt==61 else (h+3)//4)
        if at+size>len(data):raise ValueError('Truncated scalar AO mip')
        levels.append((w,h,pitch,data[at:at+size]));at+=size
    if at!=len(data):raise ValueError('Unexpected scalar AO trailing bytes')
    return width,height,fmt,levels


def convert(source,destination,dll,*,verify=True,output_format='swatchbin',pixel_format='r8',texture_guid=None):
    data=Path(source).read_bytes()
    if len(data)<148:raise ValueError('Truncated AO DDS')
    fmt=struct.unpack_from('<I',data,128)[0]
    if fmt in (98,99):
        return bc7_alpha(source,destination,dll,verify=verify,output_format=output_format,pixel_format=pixel_format,texture_guid=texture_guid)
    if output_format!='swatchbin':raise ValueError('Scalar AO adapter writes swatchbin only')
    if Path(source).resolve()==Path(destination).resolve():raise ValueError('AO input cannot be overwritten')
    width,height,fmt,levels=scalar_levels(source)
    with XGTexture(dll,width,height,len(levels),fmt=fmt) as texture:
        tiled=C.create_string_buffer(texture.size)
        for mip,(_,_,pitch,pixels) in enumerate(levels):
            linear=C.create_string_buffer(pixels,len(pixels));texture.copy(tiled,linear,mip,pitch,len(pixels))
            if verify:
                restored=C.create_string_buffer(len(pixels));texture.copy(tiled,restored,mip,pitch,len(pixels),detile=True)
                if restored.raw!=pixels:raise ValueError('Scalar AO native tiling roundtrip failed')
        with Path(destination).open('xb') as out:
            out.write(swatchbin_header(width,height,len(levels),texture.size,texture_guid,19 if fmt==61 else 3));out.write(tiled.raw)
    return width,height,len(levels)
