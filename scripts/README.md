# Build the Windows app

Use Python 3.11 and the pinned dependencies:

```powershell
python -m venv .build-env
.build-env\Scripts\python -m pip install -r scripts/requirements-build.txt
.build-env\Scripts\python scripts/build_windows.py --dist dist --work build
.build-env\Scripts\python scripts/package_portable.py --app dist --resources PATH_TO_PREPARED_RESOURCES --output ForzaPort0.10.4
```

The output puts ForzaPort.exe and README.txt at the top level, with Runtime and all notices under Dependencies. Resource folders are detected relative to the EXE. Missing conversion/vendor/game resources remain external by default. `--include-private-resources` is for an owner's local evaluation folder, not redistribution clearance.

Build on Windows. Python and Tcl/Tk are bundled; ModelProbe, .NET and game resources are separately supplied. Keep all notices. The EXE is unsigned.

`ForzaPort.exe --smoke-test RESULT_PATH` checks hidden GUI startup and writes `GUI_STARTED_AND_CLOSED_NO_CONVERSION_OR_INSTALL`. It does not launch FH2 or install a car.
