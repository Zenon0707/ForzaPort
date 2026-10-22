# ForzaPort 0.10.5

Convert a Forza Horizon 6 car for Forza Horizon 2, then export it or add it to your game.

## Start here

1. Extract the whole ZIP. Do not run the app from inside the ZIP.
2. Open **ForzaPort.exe**.
3. Open **Settings**, choose your **FH2 / Azimuth folder**, then click **Check setup**.
4. If asked, allow **Prepare / update runtime**. Close FH2 first.
5. Open **Convert**, choose your source car ZIP, then click **Convert archive**.
6. When the build finishes, choose **Export ZIP** to save it, or **Add to game** to install it.
7. Start FH2 yourself and find the added car in the Autoshow.

Building a car does not install it. To install an already converted ZIP, choose that ZIP on the Convert page and click **Add package to game**.

## Folder layout

```text
ForzaPort0.10.5/
  ForzaPort.exe
  README.txt
  Dependencies/
```

Keep the EXE and Dependencies folder together. Supplied resources are detected automatically. If a resource is missing, Settings explains what you need; individual paths are under **Advanced resource paths**.

## What you need

- Windows x64 and the supported **Azimuth 0.9.10** FH2 installation.
- **.NET 8 x64 Runtime** for the conversion helper. Python is included in the EXE.
- Your own FH6 car ZIP, readable source database, source Materials.zip and the matching conversion helper/native dependencies.
- Official Extra Options **0.2.98**, supplied in the dependency layout where included. The app can prepare it with backup and undo.

Game data and dependencies with unresolved redistribution rights are not supplied in the shareable tester ZIP. See `Dependencies/SETUP.txt`. An NDA does not replace dependency redistribution permission.

## Removing an import

Close FH2. Click **Undo / recover import** and choose the receipt created when you added that car. Keep the game's `_forzaport-backups` folder. If the app refuses because a shared file changed, stop and keep the error; do not delete files or replace the database manually.

## Current test status

A user has confirmed that a converted FH6 car installs, FH2 starts, and its model renders in the Autoshow with 0.10.4. Driving that fresh import is **not yet confirmed**. Earlier manually repaired cars do not prove that every repair is reproduced by a fresh conversion.

0.10.5 adds source-driven body-kit ownership and conditional part conversion for supported rigid layouts. Kit selection and driving require user testing. Use the matching helper in the supplied Dependencies folder; older helpers are rejected by setup.

This is an evaluation build. Materials, interiors, driver alignment, lights, animations, upgrades and physics can still need work. FH5 support is experimental. Whole-roster batch conversion is not release-ready.

## Source and credits

This repository contains the converter, GUI, tests and build scripts. Development-machine paths and historical investigation reports are kept locally rather than presented as user instructions. See [credits and dependency notices](CREDITS.md), [source navigation](docs/CODEBASE_MAP.md) and [build instructions](scripts/README.md).

Older downloads in GitHub Releases may predate this evaluation build; check the version before testing.
