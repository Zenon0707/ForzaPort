# Workshop desktop preview

The new development frontend puts supported operations behind a desktop form. The existing GitHub release is older; it has not been replaced by this local build.

## User workflow

1. Open ForzaPort.exe. **Roster** is the default page; **One car** handles individual imports. The large **Port roster** button currently reviews readiness and explicitly reports that bulk conversion is incomplete. It does not install a roster.
2. Choose **Inspect archive** for FH5/FH6 model inspection without a source database, or **Build FH6 package** for the supported database-backed conversion pipeline.
3. Configure shared paths in **Settings**, then save your setup. On **One car**, choose the source ZIP and review the suggested in-game name. ZIP selection generates a new identity and a fresh output folder automatically. Both remain editable in Settings. For package builds, Settings needs a readable source database, FH2 test folder, source materials and texture runtime. The donor dropdown reads native cars from the selected game database; automatic compatible donor selection is the default.
4. Review the request, then run it. Processing runs in a background worker. Results and remaining feature gaps appear in the log. **Open results folder** opens the generated reports.
5. After a successful package build, **Verify built package** and **Install built package** are separate actions. Installation remains guarded by game-closed and baseline-hash checks and creates rollback receipts. **Undo installation** uses a selected receipt.

**Save setup / Load setup** avoids re-entering source/resource paths for later builds. Existing output folders are not overwritten. Loading a setup whose output already exists selects a fresh timestamped path. Starting a new build clears the previous install target, preventing an old package from being mistaken for a failed new build.

## What this does not promise

Archive inspection produces converted models and reports, not a registered playable car. In particular, no readable FH5 database means the tool cannot infer source power, handling, PI or upgrade physics. KITT's scanner and special animations need additional work despite passing rest-geometry conversion.

FH6 package building invokes the current `--all-supported` recipe. Supported source aero, stock physics and other adapters are automated; full body-kit migration, driver IK, mirrors, complete lamp masks, final dashboards and arbitrary animations remain incomplete. The recipe is not yet end-to-end validated for every car. Conversion resources and .NET8 must be prepared separately; this source checkout is not a self-contained public distribution of third-party helper code or proprietary runtimes.

## Packaging and verification

`worker_process.py` dispatches backend modules through the same EXE when frozen, rather than trying to run missing `.py` files or invoking a separate Python installation. Native registration, model conversion and installer subprocesses use this dispatch path. The build script includes backend modules explicitly and retains the Python/Tcl/Tk/PyInstaller notices.

175 Python tests pass. Packaged UI startup, FH5 KITT archive inspection and a nested native registration/clone worker passed local tests. No game was launched or game files changed by these frontend tests. The supported full-car recipe still requires broader integration and gameplay testing before release.
