# Single-car workshop preview

The current local app opens on **Single car**. The public GitHub release remains older.

1. Choose FH5 or FH6 and a source ZIP, then review the name and donor. ZIP selection generates a separate identity and a fresh build folder.
2. Click **Build car package**. Nothing is installed. **Inspect only** remains available for geometry research.
3. Review the result, then **Export package ZIP**, **Verify**, or **Install into FH2** separately. Installation checks the target snapshot and game-closed state and keeps rollback receipts.

Configure resources in **Settings** once. A `ForzaPort-setup.json` beside the EXE is loaded automatically; Save setup / Load setup also work. The local prepared profile points at this workspace's resources; those third-party tools/runtimes are not bundled for redistribution. Python and application data profiles are included in the EXE.

FH6 builds use source database calibration and supported adapters. Factory colours preserve source RGB/order using deterministic native solid-finish approximation; exact metallic/pearl finishes remain unsupported. Source tyres, visual branches, physics topologies or atlas layouts that cannot be safely translated can still stop a build. Source thumbnails remain optional. A successful package can still lack driver, mirrors, displays or other features; read the coverage report.

FH5 builds use an experimental stock shell/cabin path with native donor physics, sound, running gear, cameras and driver clips. No FH5 database is required, but source power, PI and handling are not inferred. Native-compatible material roles and controller bindings are approximations. Known verified donor profiles override name similarity: KITT uses the 1987 third-generation Pontiac, not the more similarly named 1977 car. Unsupported special controllers and pursuit/scanner behavior remain gaps.

Exports contain the sealed package, not source archives, tools or private build logs. They are tied to the database/dependency snapshot used for that build; they are not arbitrary merge patches for another user's differently modded installation. Build again after roster changes when a baseline check fails. Existing exports and build folders are never overwritten.

Export/verify/install controls stay disabled until a successful package build. Editing inputs invalidates the previous install target. Failed and inspected-only builds cannot become install targets. Roster remains a secondary preview; bulk conversion is incomplete.

All backend subprocesses use `process_runner.py`, which passes CREATE_NO_WINDOW on Windows and retains captured output/errors. Frozen workers dispatch through the same EXE. Prepared model/texture/Granny resources remain external and separately supplied.

189 regressions and two full sealed-package audits pass. The packaged app completed an FH5 KITT build and ZIP export. The quiet build passed startup, a real .NET inspection worker and export. No game was launched by the agent.

## Portable setup and appearance

Settings includes a dark-mode toggle. Appearance is saved in `ForzaPort-preferences.json` beside the executable, independently of conversion inputs. The title subtitle has been removed.

The local workshop build is not yet a self-contained public converter distribution. Python and the UI are bundled; ModelProbe and its dependencies, .NET 8, Granny, and the texture runtime are external. Dependency provenance and redistribution permissions still need resolving before a public bundle. Do not distribute the private local setup file, which contains machine-specific paths.

A prepared `ForzaPort-setup.json` beside the EXE loads automatically. This is saved configuration, not automatic discovery. A new user must select their own FH2/Azimuth installation, converter resources and source car archive. FH6 also needs a readable source database and source materials; thumbnails are optional. FH5 donor previews do not need a readable source database. Shared paths can be saved once; subsequent imports select a car ZIP, review its name/donor, then build, export or install separately. Source archives, databases and game runtime assets are not included. Clean-machine setup and dependency packaging remain release work.

The cabin build adds source texture-semantic transfers, native diffuse-tint approximations and dedicated high-detail cockpit variants. Fresh FH5 KITT and FH6 GR GT full builds/package validation pass; installed source-cabin revisions were also verified separately. Requires the matching updated ModelProbe tool, including `--finish-tint` and `--cockpit-detail`. This does not implement arbitrary source animation controllers or portable recipient-side registration.


## Build feedback and known wheel repairs

The bottom console shows short phase/report notices followed by a readable result with Wheels, Driver placement, Dashboard/screens and Animations first. Complete worker output and a text summary are retained under each build's `logs` folder, outside the sealed package. Non-build operations keep logs under `Documents/Codex/ForzaPort Logs`. The CLI `tools/json_digest.py` and desktop use one shared summariser.

The normal FH6 source-cabin build now converts source wheels dynamically. Historical `_forzaport-recipes/wheels` caches remain repair evidence, not a required production input. Source draw/geometry and staged alias checks reject donor substitution. Native matte/rubber finish approximations are reported. Driver camera placement and actual driver clip/hand retargeting remain separate features.

## 0.10.0 development workflow

Use **Check conversion setup** in Settings before building: it checks .NET 8, the matching helper capabilities, the steering library and texture runtime. **Build car** now invokes dynamic source stock-wheel conversion and supported static-skinned attachment recovery. No private wheel cache is required. Unsupported features and gameplay uncertainty remain in the result report.

**Build multiple ZIPs** queues FH6 archives through the same backend, isolates each output and continues after a failed car. Successful jobs remain available in the results folder. These are independent baseline-specific packages: there is no combined batch install, and installing one changes the target baseline for the others. Do not combine their databases manually. The universal converter remains incomplete; see [current capabilities](CONVERSION_CAPABILITY_MATRIX.md).

## Building the app-only distribution

In a prepared Windows Python build environment, run `python scripts/build_windows.py --dist <new-output-folder> --work <build-folder> --zip`. The ZIP allowlists the EXE, build identity and notices; existing setup, preferences, logs, game assets and external tools are excluded. `BUILD.json` records the source revision, dirty-tree flag and executable SHA-256. Use a clean committed tree for a traceable release. Never present this app-only ZIP as including all conversion prerequisites.
