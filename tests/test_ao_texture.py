import struct
import tempfile
import unittest
from pathlib import Path
from rock_ao import dds_header
from ao_texture import scalar_levels


def scalar_dds(fmt,width=7,height=5,mips=3):
    payload=b''
    for i in range(mips):
        w,h=max(1,width>>i),max(1,height>>i)
        size=w*h if fmt==61 else ((w+3)//4)*((h+3)//4)*8
        payload+=bytes([i+23])*size
    return dds_header(width,height,mips,b'DX10',width if fmt==61 else ((width+3)//4)*((height+3)//4)*8,compressed=fmt==80)+struct.pack('<5I',fmt,3,0,1,0)+payload


class ScalarAOTests(unittest.TestCase):
    def test_scalar_mips_and_edge_blocks(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.dds'
            for fmt,lengths in [(61,[35,6,1]),(80,[32,8,8])]:
                p.write_bytes(scalar_dds(fmt));w,h,f,levels=scalar_levels(p)
                self.assertEqual((w,h,f),(7,5,fmt));self.assertEqual([len(x[3]) for x in levels],lengths)
                self.assertEqual([x[3][0] for x in levels],[23,24,25])
    def test_corrupt_scalar_payload_is_not_unsupported_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.dds';p.write_bytes(scalar_dds(80)[:-1])
            with self.assertRaisesRegex(ValueError,'Truncated'):scalar_levels(p)
    def test_arrays_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.dds';data=bytearray(scalar_dds(61));struct.pack_into('<I',data,140,2);p.write_bytes(data)
            with self.assertRaisesRegex(ValueError,'layout'):scalar_levels(p)
