# 0.10.1 evaluation — runtime dependency correction

The earlier RC1 was not a gameplay-verified fresh converter. Its app/helper/recipient workflow checks did not reproduce the complete working C-drive runtime environment.

## Confirmed packaging defect

The working development installation has a ForzaPort-modified Extra Options `winmm.dll`. `runtime/extra-options/features/media_overrides.c` mounts `game:\mediapc` and `mediaoverride` over `game:\media` and routes nested resources through the filesystem. The converter installs into mediapc but RC1 neither checked nor installed that dependency. The clean B-drive test lacks the root proxy. The bundled runtime's `adapters/azimuth.c:arm_loader` requires the exact Azimuth 0.9.10 hash; B-drive is 0.9.9 and differs. This establishes a missing dependency/version mismatch, **not proof that every reported geometry or crash symptom is resolved**.

## Implemented

- Settings has Prepare FH2 runtime and Undo / recover runtime setup. Exact host, original TLS helper and known proxy hashes are checked. No executable/vendor TLS replacement or game launch occurs. Other root proxies are refused, existing INI settings are preserved, optional features in a new INI are disabled, and dependency installation has a separate receipt. Undo refuses installed imports or subsequently modified files.
- Both incremental and legacy Add Car/Verify require the runtime. Undo/recovery of existing car imports remains possible without it.
- Setup checks include the game runtime. Matching colocated ModelProbe, texture runtime and source resources are discovered without developer absolute paths.
- The existing generic conversion passes remain the normal worker path; this increment does not patch an individual car or alter geometry to mask the missing runtime.

## Tester workflow

1. Supply the exact Azimuth 0.9.10 distribution and its original TLS helper. Obtain these separately; ForzaPort never replaces them. Do not select the current B-drive 0.9.9 target.
2. Supply the external conversion dependencies listed in RELEASE_CANDIDATE.md. Place the matching helper in ModelProbe, texture DLLs in TextureRuntime and source SQLite/material ZIP in SourceResources, adjacent to App. No private setup JSON is needed.
3. Open App/ForzaPort.exe. Select the game, Prepare FH2 runtime, Check conversion setup. Choose an FH6 car ZIP and Build car. Review coverage, Export or Add Car. No manual repair script is part of this flow.
4. User runtime acceptance: check body identity, rims stopped/moving, loading, steering, lights and save/reload. Offline completion is not gameplay acceptance. Preserve receipts and do not distribute an entire modified game database.

## Validation and remaining gate

62 focused regressions pass (runtime/version refusal, installation/rollback, imported dependency guard, bundle discovery, existing wheels, driver/steering, packages and workshop requests). Reports and the isolated target are under workspace outputs/day80-consolidation. No live installation, save or original archive was changed.

The frozen 0.10.1 EXE completed a fresh Porsche all-supported conversion, producing a 584-file delta package. Frozen GUI startup, ZIP export, isolated Add Car and undo passed. The exported ZIP also imported into a second isolated recipient using the original clean B-drive native database/locales, allocating ID2502 across 54 namespaces with the supported 0.9.10 runtime. These are offline checks; no game was launched.

The private local bundle and executable/helper hashes are recorded in LOCAL_DEVELOPMENT_MAP.md. Source body runtime selection and source-wheel deformation still require gameplay acceptance on the supported runtime. Full display/material/controller fidelity is not claimed. Unresolved third-party redistribution dependencies remain external to the tester ZIP; an NDA does not itself establish redistribution permission.
