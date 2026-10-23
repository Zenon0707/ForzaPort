import json,tempfile,unittest,shutil
from pathlib import Path
from unittest.mock import patch
from analog_gauges import stage
class GaugePublishTests(unittest.TestCase):
 def test_no_supported_gauges_does_not_replace_native_files(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);own=r/'own';own.mkdir();(own/'OWN.carbin').write_bytes(b'original');out=r/'out'
   def run(*a,**k):out.mkdir();(out/'report.json').write_text(json.dumps(dict(bindings=[],files=[])))
   with patch('analog_gauges.run_process',side_effect=run):report=stage(r/'source',r/'native',own,out,r/'tool')
   self.assertFalse(report['runtimeVerified']);self.assertEqual((own/'OWN.carbin').read_bytes(),b'original')
 def test_unsafe_helper_payload_refused(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);own=r/'own';own.mkdir();out=r/'out'
   def run(*a,**k):out.mkdir();(out/'report.json').write_text(json.dumps(dict(bindings=[{}],files=['../escape.modelbin'])))
   with patch('analog_gauges.run_process',side_effect=run),self.assertRaisesRegex(ValueError,'Unsafe'):stage(r/'s',r/'n',own,out,r/'tool')
 def test_failed_scene_publication_restores_all_originals(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);own=r/'own';own.mkdir();(own/'OWN.carbin').write_bytes(b'original');out=r/'out'
   def run(*a,**k):
    (out/'files/instruments').mkdir(parents=True);(out/'files/instruments/needle.modelbin').write_bytes(b'needle');(out/'files/OWN.carbin').write_bytes(b'changed')
    (out/'report.json').write_text(json.dumps(dict(bindings=[{}],files=['instruments/needle.modelbin','OWN.carbin'])))
   copier=shutil.copy2
   def copy(source,target):
    if Path(target).suffix=='.carbin':raise OSError('synthetic publish failure')
    return copier(source,target)
   with patch('analog_gauges.run_process',side_effect=run),patch('analog_gauges.shutil.copy2',side_effect=copy),self.assertRaises(OSError):stage(r/'s',r/'n',own,out,r/'tool')
   self.assertEqual((own/'OWN.carbin').read_bytes(),b'original');self.assertFalse((own/'instruments/needle.modelbin').exists())
 def test_digital_binding_preserves_scene_and_reports_approximation(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=Path(tmp);own=r/'own';(own/'source_shell').mkdir(parents=True);(own/'OWN.carbin').write_bytes(b'original');(own/'source_shell/cluster.modelbin').write_bytes(b'old');out=r/'out'
   def run(*a,**k):
    (out/'files/source_shell').mkdir(parents=True);(out/'files/source_shell/cluster.modelbin').write_bytes(b'native display binding');(out/'report.json').write_text(json.dumps(dict(bindings=[{}],files=['source_shell/cluster.modelbin'])))
   with patch('analog_gauges.run_process',side_effect=run):report=stage(r/'s',r/'n',own,out,r/'tool',command='--stage-digital-gauges')
   self.assertFalse(report['sourceAccurate']);self.assertFalse(report['runtimeVerified']);self.assertEqual((own/'OWN.carbin').read_bytes(),b'original')
