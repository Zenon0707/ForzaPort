"""Run regressions and optional sealed-package audits; emit machine-readable results."""
import argparse,contextlib,hashlib,io,json,tempfile,time,unittest
from pathlib import Path
from package_validation import validate


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',action='append',default=[]);p.add_argument('--output',required=True);a=p.parse_args()
 out=Path(a.output).resolve();out.parent.mkdir(parents=True,exist_ok=True)
 for package in a.package:
  if out.is_relative_to(Path(package).resolve()):p.error('Report must be outside audited packages')
 start=time.monotonic();stream=io.StringIO()
 with tempfile.TemporaryDirectory(prefix='forzaport-validation-',dir=out.parent) as tmp:
  old=tempfile.tempdir;tempfile.tempdir=tmp
  try:
   suite=unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parents[1]/'tests'),pattern='test_*.py')
   with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
  finally:tempfile.tempdir=old
 packages=[]
 for path in a.package:
  try:packages.append(dict(package=str(Path(path).resolve()),passed=True,report=validate(path)))
  except Exception as exc:packages.append(dict(package=str(Path(path).resolve()),passed=False,error=f'{type(exc).__name__}: {exc}'))
 passed=result.wasSuccessful() and all(r['passed'] for r in packages)
 report=dict(schemaVersion=1,status='PASSED_RUNTIME_UNVERIFIED' if passed else 'FAILED',testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),durationSeconds=round(time.monotonic()-start,3),packages=packages,testLog=stream.getvalue(),limitations=['No game launch, driving, audio, rendering or save-progression validation.'])
 out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(f"{report['status']}: {result.testsRun} tests, {len(packages)} packages; {out}")
 return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
