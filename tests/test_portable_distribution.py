import importlib.util,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('package_portable',Path(__file__).resolve().parents[1]/'scripts/package_portable.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class DistributionTests(unittest.TestCase):
 def test_tester_tools_do_not_include_user_database_or_materials(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);app=root/'app';app.mkdir();(app/'ForzaPort.exe').write_bytes(b'fixture');(app/'licenses').mkdir()
   resources=root/'resources'
   for folder,name in [('Runtime','winmm.dll'),('ExperimentalRuntime','winmm.dll'),('ModelProbe','ModelProbe.dll'),('TextureRuntime','xg.dll'),('SourceResources','gamedbRC.decrypted.sqlite'),('SourceResources','Materials.zip')]:
    p=resources/folder/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'fixture')
   output=module.package(app,resources,root/'tester',tools=True)
   self.assertTrue((output/'Dependencies/ModelProbe/ModelProbe.dll').is_file())
   self.assertTrue((output/'Dependencies/TextureRuntime/xg.dll').is_file())
   self.assertTrue((output/'Dependencies/ExperimentalRuntime/winmm.dll').is_file())
   self.assertFalse(list((output/'Dependencies/SourceResources').iterdir()))
   manifest=json.loads((output/'Dependencies/MANIFEST.json').read_text())
   self.assertFalse(manifest['privateResourcesIncluded']);self.assertTrue(manifest['preparedToolsIncluded'])
   self.assertFalse(any('gamedb' in r['path'] or 'Materials.zip' in r['path'] for r in manifest['files']))

if __name__=='__main__':unittest.main()
