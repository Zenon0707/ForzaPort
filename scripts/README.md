# Build the desktop EXE

On Windows with Python 3.11 or newer:

1. Create a local build environment: `python -m venv .build-env`
2. Install build dependencies: `.build-env\Scripts\python -m pip install -r scripts/requirements-build.txt`
3. Build: `.build-env\Scripts\python scripts/build_windows.py`
4. Open `dist/ForzaPort.exe`.

The EXE includes Python and Tcl/Tk. It contains the roster preview and sealed-package installer/undo backend, not the compiled ModelProbe converter or game data. Build on Windows; PyInstaller does not cross-build this Windows app on Linux. Include applicable Python/Tcl/Tk/PyInstaller notices alongside any distributed executable. The current build is unsigned.

For automated smoke testing, `ForzaPort.exe --smoke-test RESULT_PATH` creates the UI hidden, processes an update, closes it and writes `UI_STARTED_AND_CLOSED` to that file. It does not start a game or modify game files.
