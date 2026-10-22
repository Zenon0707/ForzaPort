#!/usr/bin/env python3
# Contributed by Rock; integrated with express permission, 22 October 2026.
# See CREDITS.md. Permission for this code does not cover redistribution of xg.dll.
"""Extract BC7 DDS alpha into an Xbox One R8_UNORM or BC4_UNORM texture.

Requires 64-bit Windows Python, Pillow, and the native Xbox One PC xg.dll
(for example the one supplied with your ForzaTech Studio installation).
"""
from __future__ import annotations

import argparse
import ctypes as C
import io
import os
from pathlib import Path
import struct
import sys
import uuid


U32 = C.c_uint32
U64 = C.c_uint64
PTR = C.c_void_p


class Texture2DDesc(C.Structure):
    _fields_ = [(name, U32) for name in (
        "width", "height", "mips", "array_size", "format", "sample_count",
        "sample_quality", "usage", "bind_flags", "cpu_access", "misc_flags",
        "esram_offset", "esram_usage", "tile_mode", "pitch")]


def check_hr(hr: int, operation: str) -> None:
    if hr < 0:
        raise ValueError(f"{operation} failed: HRESULT 0x{hr & 0xffffffff:08X}")


class XGTexture:
    """Xbox One XDK address-computer interface, using its native vtable."""

    def __init__(self, dll, width, height, mips, fmt=61, tile_mode=14):
        self.pointer = PTR()
        self.dll = dll  # Keep the module loaded for the object's lifetime.
        desc = Texture2DDesc(width, height, mips, 1, fmt, 1, 0, 0, 8,
                             0, 0, 0, 0, tile_mode, 0)
        create = dll.XGCreateTexture2DComputer
        create.argtypes = [C.POINTER(Texture2DDesc), C.POINTER(PTR)]
        create.restype = C.c_int32
        check_hr(create(C.byref(desc), C.byref(self.pointer)), "Create texture layout")
        if not self.pointer:
            raise ValueError("xg.dll returned an empty texture address computer")
        self.size = self.method(3, U64)()
        self.alignment = self.method(4, U64)()
        if not 0 < self.size <= 0xffffffff or not 0 < self.alignment <= 0xffffffff:
            self.close()
            raise ValueError("Texture layout is too large or invalid")

    def method(self, slot, result, *args):
        vtable = C.cast(self.pointer, C.POINTER(C.POINTER(PTR))).contents
        function = C.WINFUNCTYPE(result, PTR, *args)(vtable[slot])
        return lambda *values: function(self.pointer, *values)

    def copy(self, tiled, linear, mip, row_pitch, slice_pitch, *, detile=False):
        # Native API: resource base, plane, subresource, linear base, row/slice pitch.
        function = self.method(9 if detile else 8, C.c_int32,
                               PTR, U32, U32, PTR, U32, U32)
        destination, source = (linear, tiled) if detile else (tiled, linear)
        check_hr(function(destination, 0, mip, source, row_pitch, slice_pitch),
                 "Detile texture" if detile else "Tile texture")

    def offset(self, mip, x, y):
        return self.method(6, U64, U32, U32, U32, U32, U32, U32)(
            0, mip, x, y, 0, 0)

    def close(self):
        if self.pointer:
            self.method(1, None)()
            self.pointer = PTR()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def dds_header(width, height, mips, fourcc, pitch, *, compressed=False):
    flags = 0x1007 | (0x80000 if compressed else 8)
    caps = 0x1000
    if mips > 1:
        flags |= 0x20000
        caps |= 0x400008
    return (b"DDS " + struct.pack("<7I", 124, flags, height, width, pitch, 0, mips)
            + bytes(44) + struct.pack("<II4s5I", 32, 4, fourcc, 0, 0, 0, 0, 0)
            + struct.pack("<5I", caps, 0, 0, 0, 0))


def read_bc7(path):
    data = Path(path).read_bytes()
    if len(data) < 148 or data[:4] != b"DDS ":
        raise ValueError("Input is not a complete DX10 DDS file")
    h = struct.unpack_from("<31I", data, 4)
    if h[0] != 124 or h[18] != 32 or not h[19] & 4:
        raise ValueError("Invalid DDS header")
    if data[84:88] != b"DX10":
        raise ValueError("Input must be a linear DX10 BC7 DDS; tiled Xbox DDS input is unsupported")
    fmt, dimension, misc, array_size, _ = struct.unpack_from("<5I", data, 128)
    if fmt not in (98, 99):
        raise ValueError(f"Expected BC7_UNORM (98) or BC7_UNORM_SRGB (99), got {fmt}")
    if dimension != 3 or array_size != 1 or misc & 4 or h[5] > 1 or h[27] & 0x200:
        raise ValueError("Only single 2D textures are supported, not arrays, cubes or volumes")
    width, height, mips = h[3], h[2], h[6] or 1
    if not 1 <= width <= 16384 or not 1 <= height <= 16384:
        raise ValueError("Texture dimensions must be between 1 and 16384")
    if not 1 <= mips <= max(width, height).bit_length():
        raise ValueError("Invalid mip count")
    levels = []
    position = 148
    for mip in range(mips):
        w, hh = max(1, width >> mip), max(1, height >> mip)
        size = ((w + 3) // 4) * ((hh + 3) // 4) * 16
        if position + size > len(data):
            raise ValueError(f"Input is truncated at mip {mip}")
        levels.append((w, hh, data[position:position + size]))
        position += size
    if position != len(data):
        raise ValueError(f"Unexpected {len(data) - position} trailing bytes in input DDS")
    return width, height, fmt, levels


def load_xg(path=None):
    if os.name != "nt" or C.sizeof(PTR) != 8:
        raise ValueError("64-bit Windows Python is required by xg.dll")
    candidates = [Path(path)] if path else [Path(__file__).resolve().with_name("xg.dll")]
    if not path and os.environ.get("XG_DLL"):
        candidates.insert(0, Path(os.environ["XG_DLL"]))
    for candidate in candidates:
        if candidate.is_file():
            try:
                dll = C.CDLL(str(candidate.resolve()))
                getattr(dll, "XGCreateTexture2DComputer")
                return dll
            except (OSError, AttributeError) as exc:
                raise ValueError(f"Cannot use Xbox One PC xg.dll at {candidate}: {exc}") from exc
    raise ValueError("Supply --xg-dll PATH, set XG_DLL, or place Xbox One PC xg.dll beside this script")


def encode_bc4(alpha, width, height):
    """Encode unsigned BC4 blocks using range endpoints and nearest indices.

    BC4 is lossy. Partial 4x4 blocks repeat the nearest edge texel.
    """
    output = bytearray()
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            pixels = [alpha[min(by+y, height-1)*width + min(bx+x, width-1)]
                      for y in range(4) for x in range(4)]
            high, low = max(pixels), min(pixels)
            palette = ([high, low] + [( (7-i)*high + i*low)//7 for i in range(1, 7)]
                       if high > low else [high]*6 + [0, 255])
            indices = sum(min(range(8), key=lambda n: abs(value-palette[n])) << (3*i)
                          for i, value in enumerate(pixels))
            output.extend(bytes((high, low)) + indices.to_bytes(6, 'little'))
    return bytes(output)


def swatchbin_header(width, height, mips, data_size, texture_guid=None, encoding=19):
    """FH2-compatible gruB 1.1, TextureContentBlob 2.0 (Durango).

    Layout checked against ForzaTools.Bundles' native serializer and reader.
    Encoding 19 is R8; colour profiles/transcoding/domain/flags default to 0.
    """
    guid = uuid.UUID(str(texture_guid)) if texture_guid else uuid.uuid4()
    content = (guid.bytes_le
               + struct.pack('<6H3BI', width, height, 1, width, height, 1,
                             mips, mips, 0, 14 | (encoding << 5)) + b'\0')
    assert len(content) == 36
    # HCXT descriptor emitted by ForzaTools for a 36-byte Durango header.
    metadata = b'HCXT' + bytes.fromhex('31020800') + content
    data_offset = 20 + 24 + len(metadata)
    return (b'burG' + struct.pack('<BBHIII', 1, 1, 0, data_offset,
                                 data_offset + data_size, 1)
            + b'BCXT' + struct.pack('<BBHIIII', 2, 0, 1, 44, data_offset,
                                   data_size, data_size) + metadata)


def convert(source, destination, dll, *, force=False, xdk_version=0, verify=False,
            output_format=None, texture_guid=None, pixel_format='r8'):
    from PIL import Image

    source, destination = Path(source), Path(destination)
    output_format = output_format or ('swatchbin' if destination.suffix.lower() == '.swatchbin' else 'dds')
    if output_format not in ('dds', 'swatchbin'):
        raise ValueError('Output format must be dds or swatchbin')
    if pixel_format not in ('r8', 'bc4'):
        raise ValueError('Pixel format must be r8 or bc4')
    compressed = pixel_format == 'bc4'
    dxgi_format, encoding = (80, 3) if compressed else (61, 19)
    if source.resolve() == destination.resolve():
        raise ValueError("Output must be different from the input")
    if destination.exists() and not force:
        raise ValueError("Output exists; use --force to replace it")
    width, height, fmt, levels = read_bc7(source)
    with XGTexture(dll, width, height, len(levels), fmt=dxgi_format) as texture:
        tiled = C.create_string_buffer(texture.size)
        for mip, (w, h, bc7) in enumerate(levels):
            # Pillow reads one DDS surface: give each source mip its own header.
            linear_dds = (dds_header(w, h, 1, b"DX10", len(bc7), compressed=True)
                          + struct.pack("<5I", fmt, 3, 0, 1, 0) + bc7)
            with Image.open(io.BytesIO(linear_dds)) as image:
                alpha = image.convert("RGBA").getchannel("A").tobytes()
            pixels = encode_bc4(alpha, w, h) if compressed else alpha
            row_pitch = ((w+3)//4)*8 if compressed else w
            slice_pitch = len(pixels)
            linear = C.create_string_buffer(pixels, slice_pitch)
            texture.copy(tiled, linear, mip, row_pitch, slice_pitch)
            if verify:
                restored = C.create_string_buffer(slice_pitch)
                texture.copy(tiled, restored, mip, row_pitch, slice_pitch, detile=True)
                if restored.raw != pixels:
                    raise ValueError(f"Native tiling round-trip failed for mip {mip}")
        top_size = ((width+3)//4)*((height+3)//4)*8 if compressed else width
        header = dds_header(width, height, len(levels), b"XBOX", top_size, compressed=compressed)
        # xdk_version=0 means unspecified; no fabricated SDK version is recorded.
        extension = struct.pack("<9I", dxgi_format, 3, 0, 1, 0, 14, texture.alignment,
                                texture.size, xdk_version)
        if output_format == 'swatchbin':
            header = swatchbin_header(width, height, len(levels), texture.size, texture_guid, encoding)
            extension = b''
        # Exclusive creation unless replacement was explicitly requested.
        with destination.open("wb" if force else "xb") as output:
            output.write(header)
            output.write(extension)
            output.write(tiled.raw)
    return width, height, len(levels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--xg-dll", type=Path, help="Xbox One PC xg.dll path")
    parser.add_argument("--force", action="store_true", help="Replace existing output")
    parser.add_argument("--format", choices=('dds', 'swatchbin'),
                        help="Output container (default: infer from output extension, otherwise DDS)")
    parser.add_argument("--pixel-format", choices=('r8', 'bc4'), default='r8',
                        help="Output pixels: r8 (lossless, default) or bc4 (lossy block compression)")
    parser.add_argument("--guid", type=uuid.UUID,
                        help="Swatchbin texture GUID (default: generate a new GUID)")
    parser.add_argument("--verify", action="store_true", help="Detile and compare every mip before saving")
    parser.add_argument("--xdk-version", type=lambda s: int(s, 0), default=0,
                        help="Optional known XDK version tag; default 0 (unspecified)")
    args = parser.parse_args()
    output = args.output or args.input.with_name(args.input.stem + "_alpha_" + args.pixel_format + "." + (args.format or 'dds'))
    try:
        if not 0 <= args.xdk_version <= 0xffffffff:
            raise ValueError("XDK version must fit a 32-bit unsigned integer")
        result = convert(args.input, output, load_xg(args.xg_dll), force=args.force,
                         xdk_version=args.xdk_version, verify=args.verify,
                         output_format=args.format, texture_guid=args.guid,
                         pixel_format=args.pixel_format)
    except (OSError, ValueError, ImportError, NotImplementedError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    print(f"Saved {output} ({result[0]} x {result[1]}, {result[2]} mip(s), {args.pixel_format.upper()}_UNORM, XG_TILE_MODE_2D_THIN)")


if __name__ == "__main__":
    main()
