# ForzaPort 0.10.0-rc1 — app-only evaluation candidate

This candidate contains the Windows application and its Python runtime. It is **not a self-contained or public-release-cleared converter**. No game assets, private setup, developer database, ModelProbe/vendor libraries, decryption keys or experimental runtime hooks are shipped. Do not advertise arbitrary-car or gameplay compatibility.

## Run and configure

1. Extract the app ZIP to a writable folder on Windows x64. Start `ForzaPort.exe`. Python is included; no Python installation is required for users.
2. In Settings choose a supported extracted FH2/Azimuth folder containing `azimuth.exe` and the `Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount` content directory. Use an isolated test copy first.
3. Supply a **complete matching prepared ModelProbe folder**, not just the DLL: `ModelProbe.dll`, its `.deps.json` and `.runtimeconfig.json`, required managed dependencies and its profiles. The capability response must include schemaVersion 1, automaticParts, sourceStockWheels and driverHipsTranslation. A redistributable upstream/helper acquisition/build route is not yet settled.
4. Supply .NET 8 x64, separately obtained `granny2_x64.dll` beside ModelProbe, and the separately obtained texture runtime folder containing `xg_x.dll` and `kernelx.dll`. These native DLLs are not redistributed here. Do not download untrusted executables to fill missing requirements.
5. For FH6 select your readable decrypted/deobfuscated source SQLite database and your source `Cars/_library/Materials.zip`. Source car ZIP basenames must match a database vehicle. Source thumbnail archives are optional. FH5 remains an experimental donor-physics preview without a readable source database.
6. Click **Check conversion setup**. It checks game layout, native/source database shape, source material archive, .NET, helper capabilities and native runtime files. Missing requirements have explicit messages. This is prerequisite validation, not proof that a car is supported.
7. Select a car ZIP, review the display name and build. Building writes a new staging folder and does not install. Review feature coverage and failures. Save your setup locally; it is not automatically discovered on another computer.
8. **Export package ZIP** exports converted assets and a registration delta, not a full database. **Add Car** or **Add package ZIP** resolves the current recipient database and unused IDs. Close FH2 first. Existing source identities are refused; safe updates are not implemented.
9. **Undo Car Import** removes only that import's unchanged records/assets; later dependants block removal. You must confirm the car is not referenced by saves/tunes/other mods. ForzaPort cannot establish save safety and never edits saves. Keep receipts/backups. An interrupted journal requires guarded recovery through the receipt picker or `install_package recover` in a source checkout.

## What is integrated

Single car builds invoke structural donor selection, supported source geometry/material adaptation, dynamic source stock wheels, static bind-pose attachment approximation, source cabin/steering, source-anchor Hips translation, data/category/physics/upgrade adapters and recipient-relative installation. There are no production wheel-cache or per-car factory-paint requirements in the normal FH6 path. Unsupported cases fail or report explicit donor/native approximation. Queue packages can be added successively; a combined batch install UI is not implemented.

## Verification boundary

The complete suite passed once at this checkpoint: **285 tests and one existing package audit**. First-run validation changes are checked separately with targeted regressions. Earlier driver evidence covers 65 clips across four regression cars and one unfamiliar Honda. Section bytes outside typed Hips ranges are preserved; cameras are not driver proof. Frozen candidate smoke results are recorded in the GitHub handoff and local `outputs/day78-rc/rc-smoke.json` once completed. Tests never launch FH2.

## Remaining public-release blockers

### Dependencies and distribution

- The repository's original code has no selected public license. The owner must choose release terms; no third-party credit supplies that permission.
- ModelProbe's parser/conversion dependency provenance and upstream redistribution/build rights are unresolved. It remains external. A stranger cannot obtain a complete converter solely from this ZIP today.
- Granny and texture runtime DLL redistribution is not cleared. Users must supply their own lawful compatible dependencies. Game archives/databases and proprietary converted assets must not be bundled in public releases without rights.
- The EXE bundles CPython, Tcl/Tk, PyInstaller bootloader/hooks and CPython's native runtime dependencies. Exact selected native hashes appear in DEPENDENCIES.json. Python.txt includes Microsoft's distributable-code conditions; Python-ThirdParty.html includes CPython's OpenSSL/zlib/other notices. Review and satisfy applicable Microsoft end-user distribution terms before public distribution. No new blanket license or legal clearance is asserted.
- The build is unsigned. Clean Windows-machine prerequisite discovery, missing-runtime behaviour and dependency acquisition still need independent acceptance testing.

### Conversion features

- Driver support is unit-scale, identity-seat-orientation Hips translation, preserving native posture/limb curves. Hand IK/reach, arbitrary scaling/orientation and complete driver-pose retargeting are unsupported.
- Doors, bonnet, boot, wipers, pop-ups and active aero do not yet have a universal FH6 controller adapter. Existing native steering is retained/adapted; individual animation successes are not general support.
- Source PBR/custom finishes, some interior displays, skinned deformation, independently authored wheel variants and unsupported engine families remain gaps. Yaris's engine-family blocker remains; hybrid and other unmatched topologies can refuse conversion.
- PI catalogue/owned-runtime equivalence, complete upgrades, physics/audio fidelity and huge-roster capacity are not established. Source finishes/audio use explicit native approximations.
- Schema/version/resource mismatches and duplicate imports refuse safely. Replacing/updating an existing imported car is not implemented. Concurrent third-party editors must be closed during installation.

### Gameplay acceptance

No new seating/hand contact, moving wheels, animation transition, light channel, Autoshow, tuning/upgrade selection, save/reload or long-session compatibility is claimed for this candidate. The user must test supported fixtures in an isolated game copy. Offline integrity, recipient coexistence and undo/recovery are separate from actual rendering/driving success.

## Rebuild the Windows EXE

Use a clean Windows x64 environment with official **CPython 3.11.9 x64** and Git. From the repository root:

```powershell
py -3.11 -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install -r scripts/requirements-build.txt
.\.venv-build\Scripts\python.exe scripts/build_windows.py --dist dist/ForzaPort-RC1 --work build/rc1 --zip
```

Use a clean committed checkout. Choose fresh output/archive paths; previous ZIPs are never overwritten. The build uses a restricted dependency-discovery PATH and refuses native libraries selected outside the CPython build installation. BUILD.json records source revision, dirty-tree flag and executable SHA-256; DEPENDENCIES.json records native library hashes/build versions. Reproducible steps do not imply byte-for-byte identical EXEs across environments. No dotnet/helper/game dependency is copied into this app ZIP.
