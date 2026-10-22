import tempfile,unittest,zipfile
from pathlib import Path
from instrument_mapping import stage
class InstrumentTests(unittest.TestCase):
 def test_exact_names_are_analysis_not_runtime_mapping(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for name in ('source','native'):
    with zipfile.ZipFile(root/(name+'.zip'),'w') as z:
     z.writestr('MojoConfig.xml','<Mojo><GaugeNormaliser Name="tachometer"><Points><Point In="0" Out="0"/><Point In="10" Out="1"/></Points></GaugeNormaliser></Mojo>')
     z.writestr('scene/interior/dash/screen_a.modelbin',b'candidate only')
   r=stage(root/'source.zip',root/'native.zip',root/'report')
   self.assertEqual(r['exactControllerNames'],['tachometer']);self.assertFalse(r['runtimeVerified']);self.assertFalse(r['sourceAccurate'])
   self.assertEqual(len(r['source']['modelCandidates']),1)
 def test_unknown_calibration_reports_without_stopping_conversion(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for name in ('source','native'):
    with zipfile.ZipFile(root/(name+'.zip'),'w') as z:z.writestr('MojoConfig.xml','<Mojo><GaugeNormaliser Name="unknown"/></Mojo>')
   r=stage(root/'source.zip',root/'native.zip',root/'report')
   self.assertEqual(r['status'],'UNSUPPORTED_INSTRUMENT_DECLARATIONS')
