# Chat mode handoff and local file map

## RC1 fresh-install runtime regression

See [runtime geometry evidence and release gate](RC1_RUNTIME_GEOMETRY.md). The user's bundled RC1 in `C:\Users\Sham\Downloads\ForzaPort-RC1-Complete-Test` matches the canonical EXE/helper. The Porsche was undone by the user. Preserve the failed build at `C:\Users\Sham\Documents\Codex\ForzaPort Builds\POR_911GT3RS_23-20261021-184136-748828`; compact comparison reports are in workspace `outputs/day79-geometry`. Body resource selection and wheel runtime deformation remain unresolved; parser/registration success is not gameplay acceptance. No replacement EXE or corrected-car package is claimed.

## Final weekly release candidate — 21 October 2026

Preserved evaluation artifacts (relative to the workspace, not this Git checkout):

- **EXE:** `outputs/ForzaPort-RC1/ForzaPort.exe`
- **App ZIP:** `outputs/ForzaPort-RC1.zip` — application/Python/notices only; no game assets, private setup, helper or vendor DLLs.
- **Exact build identity/native inventory:** `outputs/ForzaPort-RC1/BUILD.json` and `DEPENDENCIES.json`. EXE built from clean commit `9859b2a`; SHA-256 `8ad34952a834eab431b4f74e5ea99ffaf55a3fad89a7c7b09bd687d33587acc7`.
- **Matching external helper:** `outputs/day78-rc/ModelProbe-helper/ModelProbe.dll`. Preserve the complete folder (runtimeconfig/deps JSON, managed DLLs, profiles and the locally supplied Granny DLL). It is copied byte-for-byte from the verified day77 helper; `outputs/day78-rc/helper-hashes.json` records every file hash. This private helper folder is not cleared for public redistribution.
- **Full-suite report:** `outputs/day78-rc/complete-suite.json` — 285 tests and one existing package passed. Four targeted first-run preflight tests passed after the final setup changes. Do not rerun the whole suite merely for a handoff.
- **Packaged smoke report/logs:** `outputs/day78-rc/rc-smoke.json` and `*-smoke.log`. The test target is exclusively `outputs/day78-rc/isolated-recipient`; no live game/saves/imports were changed. Recovery is simulated by marking an isolated completed-operation journal interrupted.
- **Driver/geometry ground truth:** previous `outputs/day77-driver` and `outputs/day75-universal` artifacts/receipts are preserved. No fresh full vehicle conversion was rerun for the final RC; packaged recipient tests use the existing Honda delta package.

First run: open EXE → Settings → select your extracted FH2/Azimuth folder, readable FH6 SQLite DB, source Materials.zip, full matching ModelProbe folder and texture runtime → Check conversion setup → choose a car ZIP → Build car → review coverage → Export/Add Car. Save setup locally. The EXE includes Python; supply .NET 8 x64, `granny2_x64.dll` and the texture runtime `xg_x.dll`/`kernelx.dll` separately. Thumbnail archives are optional. Local resource paths are not automatically configured in a stranger's ZIP.

**Release blockers:** original-code public license and helper/parser redistribution/build provenance unresolved; proprietary DLLs/game assets remain external; unsigned EXE and independent clean-machine acceptance outstanding. Driver Hips translation is partial (hand IK/posture/scaling unverified); universal vehicle controllers, complete materials/displays, wheel variants, some engine families, runtime PI/physics and whole-roster limits remain gaps. No arbitrary-car, rendering/driving, save/reload or gameplay compatibility is claimed. See [RC setup/build/blockers](RELEASE_CANDIDATE.md). Do not alter the live installation during the reset interval.


Current driver preview: `outputs/ForzaPort-Driver-Preview/ForzaPort.exe` (app-only ZIP alongside the folder). It is built from clean source commit `daf4cea` and passes UI/frozen-worker smoke checks. Select `outputs/day77-driver/tool/ModelProbe.dll`; its new driver capability is required. External native runtime dependencies remain separately supplied. No cars were installed by this increment.

Driver development outputs are under `outputs/day77-driver`. The matching prepared helper is `outputs/day77-driver/tool/ModelProbe.dll`, with the separately supplied Granny DLL alongside it. This driver increment is source code/helper staging; older frozen apps do not include the new pass until rebuilt. Four fixture clip stages are offline evidence only, not repairs installed in the live game.

## Incremental registration implementation — 21 October 2026

Normal new-car packages now use recipient-side additive deltas. Add Car rebases against the current recipient DB; shared strings and scene/upgrade IDs are rebound, and guarded row-level undo preserves later imports. Legacy repair snapshots remain exact-baseline operations. See [implementation and limits](INCREMENTAL_IMPORT.md). This supersedes older snapshot-only export/queue descriptions below. No live installation was changed.

## Primary development objective

Follow [UNIVERSAL_CONVERTER_PLAN](UNIVERSAL_CONVERTER_PLAN.md) for architecture and priorities, and [CONVERSION_CAPABILITY_MATRIX](CONVERSION_CAPABILITY_MATRIX.md) for actual support. Build reusable arbitrary-FH6 conversion passes; use Yaris, GR GT, Audi and Porsche as permanent regression fixtures. Existing local recipes/installed repairs are ground-truth evidence, not production dependencies. Paths and historical script order below describe current implementation, not the desired clean-target architecture. No new car installation is authorised by this plan.


Updated 21 October 2026. This page describes Sham's development PC, **not** a portable installation layout. Chat mode can read the GitHub documentation when available; it cannot inspect these local files or claim a local command ran. Ask the coding task for a compact report when evidence is missing.

## Read these first

1. [TEST_NOW](TEST_NOW.md): installed changes and user test checklist.
2. [STATUS](STATUS.md): chronological evidence; later user feedback overrides older claims.
3. [CONVERTER_READINESS](CONVERTER_READINESS.md) and [portable export limits](PORTABLE_EXPORT_PLAN.md).
4. This map for paths and script order. Historical experiment scripts are not the production pipeline.

## Incremental desktop artifact

`outputs/ForzaPort-Incremental-v2/ForzaPort.exe` and the app-only `outputs/ForzaPort-Incremental-v2.zip` contain the recipient-delta importer. Use the matching `outputs/day75-universal/tool-final5/ModelProbe.dll` and separately supplied runtime dependencies. No developer setup file or game assets are included in the ZIP. `outputs/day76-incremental/native-sequence-result.json` records the three-import/middle-undo/fourth-ZIP-import evidence; all targets for that task were isolated under that output directory. Older app paths below are historical.

## Current implementation checkpoint

`outputs/day75-universal` holds source-wheel, attachment, native-only target and queue regressions. `outputs/ForzaPort-Universal-Checkpoint/ForzaPort.exe` is the refreshed development app (built from clean commit `c149bee`); select the matching prepared `outputs/day75-universal/tool-final5/ModelProbe.dll` in Settings and use **Check conversion setup**. The earlier app/tool and installed cars are preserved. The normal FH6 source-cabin path now converts source stock wheels dynamically, not through `wheel_recipe_cache`; the cache remains historical ground-truth evidence. Supported skinned parts use explicit static bind-pose approximation. Queue outputs are independent packages, not a merged batch installer. Refer to the capability matrix implementation update for current limitations.

The app-only ZIP is `outputs/ForzaPort-Universal-Checkpoint.zip`. Startup, frozen `convert_car --version`, executable hash and the eight-entry ZIP allowlist passed. It excludes external converter dependencies and is not a complete public converter bundle. `BUILD.json` identifies the exact source and executable hash.

## Local paths

Workspace root:
`C:\Users\Sham\Documents\Codex\2026-10-14\files-pasted-by-the-user-project`

| Relative to workspace | Purpose |
|---|---|
| `outputs/ForzaPort-github` | Authoritative Git checkout: app, wrapper sources, tests and docs. Run Git here |
| `outputs/ModelProbe` | Prepared local helper build tree, including separately obtained parser source; not a second app checkout |
| `outputs/day71-feedback/tool/ModelProbe.dll` | Current prepared ModelProbe helper; Granny DLL sits beside it |
| `outputs/ForzaPort-SingleCar-Feedback/ForzaPort.exe` | Current local app; setup JSON beside it holds machine-specific resource paths |
| `inputs/fh2-test` | FH2 test root containing `azimuth.exe`; never launch the game from automation |
| `inputs/fh2-test/Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount` | Game content root; native assets under `media`, overrides under `mediapc` |
| `inputs/fh2-test/_forzaport-backups` | Installation receipts and rollback files; preserve them |
| `inputs/fh2-test/_forzaport-imports.json` | Recorded installed additions |
| `inputs/fh2-test/_forzaport-recipes/wheels` | Private, source-archive-hash-keyed verified wheel recipes; user game assets, never commit/share |
| `inputs/gamedbRC.decrypted.sqlite` | Readable FH6 source database |
| `inputs/FH5 gamedbRC_decrypted.sqlite` | Unreadable FH5 attempt; successful decryptor message did not make it a usable SQLite database |
| `inputs/TOY_Scallop_26.zip` | Original GR GT source archive; retain unchanged |
| `work/texture-runtime` | Prepared local native texture dependencies |
| `work/app-build/Scripts/python.exe` | Existing Python environment for frozen desktop builds |
| `outputs/day72-grgt` | Latest GR GT wheel/steering/locator repair evidence and validation-only fresh build |
| `outputs/day73-app-feedback` | App-summary/cache tests, full build logs and smoke evidence for this pass |

Other source game content is read from `B:/SteamLibrary/steamapps/common/ForzaHorizon5/media` or `ForzaHorizon6/media`. Do not copy entire source trees into Git. New GUI builds default to `C:\Users\Sham\Documents\Codex\ForzaPort Builds` with a fresh per-build folder.

## Normal script order

Use the Single car app rather than manually replaying experimental repair scripts:

1. `app/workshop_request.py:prepare` validates the archive, resources and settings. It chooses `convert_car` for FH6, `fh5_preview` for FH5, or `archive_inspect` for inspection only.
2. `app/worker_process.py` runs that backend in a hidden worker. `app/process_runner.py` keeps helper consoles hidden.
3. FH6: `app/convert_car.py:build` owns orchestration. `conversion_pipeline.configure` enables supported adapters; native registration/cloning and supported body/physics/lights/audio/upgrades/paint/vinyl stages run in that function's order. The source-cabin stage applies verified wheel recipes, source cockpit locators, steering recovery, finish translation and cockpit LODs. Do not run each historical day script over its output.
4. FH5: `app/fh5_preview.py:build` owns its separate donor-physics preview workflow. A missing source database is explicit; never describe retained donor physics/wheels/driver clips as source conversion.
5. `app/asset_package.py:finalize` rebuilds own archives/aliases. Payload hashes, feature coverage and installer preflight are sealed by the backend. Build **does not install**.
6. `app/build_feedback.py` uses shared `app/json_digest.py` to show bounded results in the app console and retain complete worker logs under the build's `logs` directory. `tools/json_digest.py` remains the CLI entry point.
7. App Verify / `app/install_package.py verify`: check a sealed package against the current target. App Export / `app/export_package.py`: export a baseline-specific ZIP. These exports are not recipient-portable registrations.
8. App Install / `app/install_package.py install`: fresh game-closed check, current baselines, backups, hashes and receipt. No game launch/save writes. Undo uses `install_package.py rollback` with a receipt and refuses later conflicting changes.

From the Git checkout, validate code before building the desktop:

```powershell
python app/validate_all.py --output validation-results/regressions.json
python tools/json_digest.py validation-results/regressions.json --max-lines 12
```

A full staged package can be included using `validate_all.py --package <build>/package --output <report-outside-package>.json`. Build the local desktop with the existing build environment and `scripts/build_windows.py`; smoke-test it using `ForzaPort.exe --smoke-test <marker-path>`. Resource dependencies remain locally prepared and the newer converter is not yet a self-contained public release.

## What is actually solved

- Porsche steering: user-confirmed working. Preserve that baseline.
- GR GT source rims: user-confirmed original wheel reused on the rebuild, geometry unchanged. Exact-source local recipes now let future FH6 app builds repeat that repair after bone/material checks. An unknown archive still retains donor wheels and reports the gap.
- Source cockpit camera/interaction anchors and source steering pivot: automated, staged and installed; camera movement **does not convert driver Hips/hands**.
- Driver clips, full interior materials, digital displays and remaining source animations: still open. Never say the car is complete because package validation passes.
- KITT cockpit: partly renders after restoring source material IDs; textures/scanner/pursuit remain incomplete.

## Avoid repeating expensive investigations

Read the feature report and saved recipe provenance first. Use the shared digest for large JSON. Reuse proven adapters and add regressions for new fixes. Never delete rollback evidence or replace a source archive. New wheel recipe registration is an explicit operator action after visual confirmation, not an automatic claim that any generated wheel looks correct. A cache hash/compatibility failure stops a build rather than silently replacing a verified source wheel with donor rims.


## Category regression follow-up

`outputs/day74-regression` holds the read-only comparison, before/after preservation proof, 236-test report, controlled mutation checks and `fresh-final/package` (not installed). `outputs/ForzaPort-SingleCar-CategoryRegression/ForzaPort.exe` is a separate staged app containing the new category/driver/wheel/visual contracts; the previous Feedback app is preserved. The generic FH6 builder now resolves categories from source/native English `CarBuckets.str` labels and hierarchy, emitting `category-report.json` and `driver-placement-report.json`. Full-package verification and installer preflight run the final contracts. See [donor regression report](GR_GT_DONOR_REGRESSION.md).
