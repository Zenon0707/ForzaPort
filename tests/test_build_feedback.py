import json,subprocess,tempfile,unittest
from pathlib import Path
from build_feedback import save_feedback,summarise_operation,new_progress

class BuildFeedbackTests(unittest.TestCase):
 def test_native_helper_cause_survives_long_python_traceback(self):
  output='Unhandled exception. System.IO.InvalidDataException: unsupported attachment\n'+('python traceback frame\n'*30)
  text=summarise_operation('convert_car',1,stdout=output)
  self.assertIn('Helper error: Unhandled exception.',text);self.assertIn('unsupported attachment',text)
 def test_driver_and_wheels_gaps_appear_before_registration(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'conversion-coverage.json').write_text(json.dumps(dict(features=dict(registration=dict(status="STAGED_RUNTIME_UNPROVEN"),driver=dict(status="UNIMPLEMENTED",evidence="Source camera only; donor Hips retained"),wheels=dict(status="PARTIAL")))))
   text=summarise_operation("convert_car",0,root,stdout="raw"*20000)
   self.assertIn("Driver placement: needs work",text);self.assertIn("donor Hips",text);self.assertLess(text.index("Wheels:"),text.index("Registration:"));self.assertNotIn("rawraw",text);self.assertIn("nothing installed",text)
 def test_logs_preserve_full_output_outside_sealed_package(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);package=root/'package';package.mkdir();raw="detail"*10000;result=subprocess.CompletedProcess([],0,raw,"error stream")
   text=save_feedback("convert_car",result,root)
   log=next((root/'logs').glob('*.log'));self.assertIn(raw,log.read_text());self.assertIn("error stream",log.read_text());self.assertFalse(list(package.iterdir()));self.assertIn(str(log),text)
 def test_undo_log_includes_operation_number_and_date(self):
  with tempfile.TemporaryDirectory() as tmp:
   result=subprocess.CompletedProcess([],0,'car removed','')
   text=save_feedback('install_package',result,log_root=tmp,log_label='Undo-operation-19-OWN')
   log=next(Path(tmp).glob('*.log'))
   self.assertIn('Undo-operation-19-OWN',log.name);self.assertIn('Operation: Undo-operation-19-OWN',text)
 def test_failure_retains_error_tail_and_bounded_console(self):
  text=summarise_operation("convert_car",1,stdout=("x"*500+"\n")*100,stderr="missing wheel dependency")
  self.assertIn("Operation failed",text);self.assertIn("missing wheel",text);self.assertLess(len(text),5000)
 def test_malformed_report_does_not_hide_finished_operation(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'conversion-coverage.json').write_text("{")
   text=summarise_operation("convert_car",0,root);self.assertIn("summary unavailable",text)
 def test_fh5_donor_retention_is_explicit(self):
  with tempfile.TemporaryDirectory() as tmp:
   self.assertIn("donor physics, wheels and driver",summarise_operation("fh5_preview",0,tmp))
 def test_progress_is_emitted_once_and_ignores_empty_files(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'upgrade-report.json';p.touch();seen=set();self.assertEqual(new_progress(root,seen),[])
   p.write_text('{}');self.assertEqual(len(new_progress(root,seen)),1);self.assertEqual(new_progress(root,seen),[])
