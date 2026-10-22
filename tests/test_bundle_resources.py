from pathlib import Path
import tempfile
import unittest
from bundle_resources import discover


class BundleTests(unittest.TestCase):
    def test_root_exe_discovers_dependencies_after_folder_move(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'moved';deps=root/'Dependencies'
            for rel in ['ModelProbe/ModelProbe.dll','TextureRuntime/xg_x.dll',
                        'TextureRuntime/kernelx.dll','SourceResources/gamedbRC.decrypted.sqlite',
                        'SourceResources/Materials.zip']:
                p=deps/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
            result=discover(root/'ForzaPort.exe')
            self.assertEqual(set(result),{'tool','runtime','database','materials'})
            self.assertTrue(all(Path(v).is_relative_to(deps) for v in result.values()))

    def test_moved_bundle_paths_and_missing_files(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'App').mkdir();(root/'ModelProbe').mkdir()
            (root/'ModelProbe/ModelProbe.dll').write_bytes(b'fixture')
            self.assertEqual(discover(root/'App/ForzaPort.exe'),dict(tool=str(root/'ModelProbe/ModelProbe.dll')))
            (root/'TextureRuntime').mkdir();(root/'TextureRuntime/xg_x.dll').write_bytes(b'fixture')
            self.assertNotIn('runtime',discover(root/'App/ForzaPort.exe'))
            (root/'TextureRuntime/kernelx.dll').write_bytes(b'fixture')
            self.assertIn('runtime',discover(root/'App/ForzaPort.exe'))
