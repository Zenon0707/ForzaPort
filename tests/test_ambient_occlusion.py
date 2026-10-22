import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from ambient_occlusion import stage
from rock_ao import read_bc7, encode_bc4, swatchbin_header, dds_header


def dds(width=8,height=8,mips=2,alpha=255):
    # BC7 mode 6, identical endpoints; opaque or transparent alpha.
    bits=1<<6
    if alpha:
        bits|=127<<(7+6*7);bits|=127<<(7+7*7);bits|=1<<63;bits|=1<<64
    block=bits.to_bytes(16,'little')
    payload=b''.join(block*(((max(1,width>>i)+3)//4)*((max(1,height>>i)+3)//4)) for i in range(mips))
    return dds_header(width,height,mips,b'DX10',((width+3)//4)*((height+3)//4)*16,compressed=True)+struct.pack('<5I',98,3,0,1,0)+payload


class AOTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.own=self.root/'own';self.own.mkdir();(self.own/'CAR.carbin').write_bytes(b'original')
        self.runtime=self.root/'runtime';self.runtime.mkdir();(self.runtime/'xg.dll').touch()

    def test_all_mips_and_truncation(self):
        p=self.root/'input.dds';p.write_bytes(dds());self.assertEqual(len(read_bc7(p)[3]),2)
        p.write_bytes(dds()[:-1])
        with self.assertRaisesRegex(ValueError,'truncated'):read_bc7(p)

    def test_synthetic_bc7_alpha_is_opaque(self):
        import io
        from PIL import Image
        with Image.open(io.BytesIO(dds())) as image:
            self.assertEqual(set(image.convert('RGBA').getchannel('A').tobytes()),{255})

    def test_bc4_edge_and_constant_blocks(self):
        block=encode_bc4(bytes([123])*35,7,5)
        self.assertEqual(len(block),32);self.assertEqual(block[:2],bytes([123,123]))

    def test_swatch_header_declares_r8(self):
        header=swatchbin_header(8,8,2,4096,'00000000-0000-0000-0000-000000000001')
        self.assertEqual(header[:4],b'burG');self.assertEqual(struct.unpack_from('<I',header,12)[0],len(header)+4096)

    def test_missing_dependency_is_explicit_and_preserves_scene(self):
        (self.runtime/'xg.dll').unlink()
        r=stage('source',self.own,self.root/'out',self.root/'ModelProbe.dll',self.runtime)
        self.assertEqual(r['status'],'UNSUPPORTED_AO_DEPENDENCY');self.assertEqual((self.own/'CAR.carbin').read_bytes(),b'original')

    def runner(self,args,**kw):
        if args[2]=='--conversion-capabilities':return SimpleNamespace(stdout=json.dumps(dict(sourceAoAlpha=True)))
        out=self.root/'out';out.mkdir();(out/'CAR.carbin').write_bytes(b'bound')
        plan=dict(scene=str(out/'CAR.carbin'),textures=[dict(input='synthetic.dds',target='textures/forzaport_ao/test.swatchbin',source='source')],bindings=[dict(model='source_shell/body')],unsupported=[])
        (out/'plan.json').write_text(json.dumps(plan))

    def test_texture_failure_does_not_publish_scene(self):
        with patch('ambient_occlusion.run_process',side_effect=self.runner),patch('rock_ao.load_xg'),patch('ao_texture.convert',side_effect=ValueError('roundtrip failed')):
            with self.assertRaisesRegex(ValueError,'roundtrip'):stage('source',self.own,self.root/'out',self.root/'ModelProbe.dll',self.runtime)
        self.assertEqual((self.own/'CAR.carbin').read_bytes(),b'original');self.assertFalse((self.own/'textures').exists())

    def test_success_publishes_verified_texture_and_scene(self):
        def convert(src,dst,dll,**kw):
            self.assertTrue(kw['verify']);self.assertEqual(kw['pixel_format'],'r8');Path(dst).write_bytes(b'texture');return 8,8,2
        with patch('ambient_occlusion.run_process',side_effect=self.runner),patch('rock_ao.load_xg'),patch('ao_texture.convert',side_effect=convert):
            r=stage('source',self.own,self.root/'out',self.root/'ModelProbe.dll',self.runtime)
        self.assertEqual((self.own/'CAR.carbin').read_bytes(),b'bound');self.assertTrue(r['textures'][0]['tileRoundtripVerified'])

if __name__=='__main__':unittest.main()
