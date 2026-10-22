# ForzaPort consolidation and repair-provenance report

22 October 2026. Scope: the converter, its GUI, recipient installer and runtime prerequisites. Vehicles are regression fixtures; none is a separate production workflow. This report distinguishes implementation, synthetic verification, historical user gameplay and current acceptance gaps.

## 1. What was wrong with the development process

Early successful results were accumulated installations, not reproducible releases. A source body was staged, then separate revisions corrected materials, exhaust headers, wheel finishes, skeleton aliases, lamps and cockpit references. User confirmation applied to that installed combination. It did not establish that the then-current generic importer replayed every revision on an untouched target.

Some repairs were later incorporated, but documentation continued mixing earlier manual success with newer automatic coverage. Additional gaps were outside model conversion: the development game had a custom runtime; clean recipients had different hosts or lacked the proxy; ZIP registration was not maintained; different installer branches chose different locale paths. Unit and parser checks did not exercise the complete runtime filesystem environment. RC1 therefore must not be described as a confirmed fresh gameplay release.

The correction is architectural: supported repairs belong in characteristic-driven passes, with sealed outputs and explicit coverage. Shared-file changes belong in one recipient transaction and receipt. A historical script or private cache is evidence, not an installation step.

## 2. Historical implementation checkpoints

Git history starts 18 October; earlier experiments are local evidence rather than a precise commit-level release history. The conversation began earlier, but dates below are the recorded Git dates, not inferred gameplay dates.

| Date / commit | Change and evidence boundary |
|---|---|
| 18 Oct, `92716e7` | Experimental runtime steering/anti-lag investigation. It included fixed fixture IDs. It is not a universal converter algorithm or a requirement of the new official-runtime profile. |
| 19 Oct, `85ced47` | Source palette, livery and tyre adapters with sealed package validation. Source appearances remained native approximations. |
| 19 Oct, `262bbf0`, `94e4d84` | Desktop roster planning and reversible import history. Roster preview did not perform roster-wide conversion/installation. |
| 19 Oct, `3fba27f` | Native paint-group correction/primary-group merging. Source colour and finish translation are separate from geometry. |
| 20 Oct, `35f7f8f` | Fixed stale buffer counts after static skin removal. Historical exhaust hangs exposed a generic malformed-model defect; buffer/header checks are now part of conversion validation. |
| 20 Oct, `71a2348` | Rim finish flattening and lamp-region experiments. Flat native wheel finishes generalised; manually authored lamp-region interpretations did not become a universal light controller. |
| 20 Oct, `1dcad6d` | Source aero/conditional graph conversion and supported-build orchestration. Source graph support remains bounded. |
| 20 Oct, `cfab633`, `4331e22` | FH5 preview and simpler build/export front end. Native donor physics/controllers remained; this was not complete source animation playback. |
| 21 Oct, `ce35ae9`, `d23b4e2` | Cabin texture semantics, cockpit detail, restoration of source mesh/material IDs and source steering binding. User steering feedback is historical evidence for installed revisions. |
| 21 Oct, `0ddd344` | Compact diagnostic output and reuse of an exact-source local wheel recipe. That cache was a bridge, not the universal conversion strategy. |
| 21 Oct, `6507bbb` | Semantic categories and explicit donor-regression contracts. Camera anchors were no longer allowed to claim driver retargeting. |
| 21 Oct, `7cb56b4` | Dynamic source wheels, supported static attachments, donor scoring and native-target staging. Normal FH6 builds no longer require the private wheel cache. |
| 21 Oct, `4891386`, `f89af3f`, `4cfcfb9` | Recipient-relative database deltas, namespace rebasing, guarded row-level undo, lock/recovery handling and clean re-import after successful undo. |
| 21 Oct, `1123e3a`, `daf4cea` | Typed native Hips-curve translation to source seat anchors. This remains partial retargeting, not posture/hand IK or full body alignment. |
| 21 Oct, `9859b2a`, `608ad1d` | RC1 packaging and offline workflow smoke checks. Fresh rendered-car gameplay was not established. |
| 22 Oct, `0fbdc20`, `826cb60` | 0.10.1 runtime setup/checks and local candidate. Offline conversions and isolated imports passed; later runtime results still failed. Missing ZIP-manifest integration was not solved by matching host/runtime hashes. |
| 22 Oct, `2bd834c` and subsequent 0.10.2 changes | Manifest integration adapted from the J-drive work, receipt-aware locale routing, mirrored locale archives, standard upstream runtime profile, streamlined GUI and test/source separation. End-user conversions and installations are delegated to the GUI. |

## 3. Repair-by-repair disposition in the normal FH6 build

“Automatic” means invoked for supported input characteristics. It does not mean perfect source fidelity or gameplay acceptance. `convert_car.build` is the owner; `conversion_pipeline.configure` enables the supported passes together.

| Area | Earlier repair / structural defect | Current automatic implementation | Remaining boundary |
|---|---|---|---|
| Donor foundation | A convenient donor leaked dimensions, category and visible choices | `donor_selection.choose`; compatibility/resource gates plus deterministic drivetrain, layout and dimension scoring | Engine/rig compatibility is bounded; no claim that every native controller fits every source |
| Identity and Autoshow | Donor registration/names remained | `registration`, `native_clone`, manufacturer and label registration through `convert_car` | Presentation can still use explicit native fallbacks; source localisation resources may be unavailable |
| Database ownership | Full developer DB snapshots were unsuitable for recipients | `registration_delta.seal/apply_database`; all owned namespaces rebased against recipient; unrelated rows checked | Unknown schema/native dependencies refuse; no save migration |
| Body/model buffers | Packed coordinates, source layout differences and incompatible skin buffers | `PositionRepair`, `NormalRepair`, `GeometryEquivalence`, automatic part probe | Indexed rest-position checks are not renderer/deformation validation |
| Static attachments | Skin data removed without recounting header buffers caused hangs | Supported bind-pose conversion plus header/buffer/layout/material count validation | Only supported static approximations; arbitrary skinned animation is not reproduced |
| Scene assembly | Source assets existed without complete native scene references | `NativeSceneClone.StageShell`, source stock graph selection and `SourceVisualGraph` | Nonidentity scene transforms/unsupported external roles remain explicit rejections or withheld features |
| Stock wheels | Installed reuse and manually corrected finishes did not reproduce fresh | `source_wheels.stage/audit` and `StockWheelPreview.ConvertSource`; dynamic source conversion, complete alias hashes and native skeleton checks | Source morph/blur/rim appearance still needs user runtime acceptance; no guessed scale constants |
| Wheel finishes | Multi-material/paint finishes gave broken reflections/colours | Texture-free native matte finish substitution by source shader role | This deliberately approximates finishes; it does not alter source geometry or guarantee motion rendering |
| Mesh/material correspondence | A material table existed but draws all selected material zero | `MeshMaterialTransfer` restores ordered source IDs with correspondence checks and post-serialization validation | Material assignment correctness does not establish PBR fidelity |
| Exterior/cabin materials | Repeated per-surface repairs recovered plastics/glass | Native material discovery, preview/surface adapters and `FinishTintPass` | Exact roughness/detail/emission/special finishes remain partial; specific old shader experiments are not silently applied universally |
| Glass | Donor/source cover roles and unsupported overlays looked wrong | Generic supported native material approximations; role-specific helpers retained as evidence | No claim every historical manual glass/lamp-cover decision is generalised |
| Cockpit detail | Wrong interior LOD/draw groups hid detail | `CockpitLod.Stage`; preserve external/AI groups while adding cockpit variants | Detail availability is not complete textures/displays |
| Seat/camera locators | Donor anchors were visibly wrong | `cabin_locators.stage`, bounded source anchor transfer | Camera movement does not move driver Hips or hands |
| Driver root | Donor driver posture remained after camera changes | `driver_alignment.stage`, typed Hips controls and source seat anchors | Native orientation, scale/posture and hand IK remain unresolved; report does not call alignment complete |
| Steering | Source steering geometry was omitted/skinned or retained wrong pivot | `steering_animation_adapter.stage`, `SteeringRecovery`, native bind adapter and aliases | Native controller approximation; independent paddles, arbitrary skeletons and hand fit are not fully supported |
| Lights | Front/rear channel interpretations differed by donor/source role | Supported native lighting/beam approximation and source part/material passes | Old hand-selected masks/regions are not a generic channel translator; brakes/reverse/indicators and active functions need broader adapters |
| Common animations | Pop-up/source-compatible cases worked through native controllers | Existing supported native controller bindings and native-motion helpers | No universal doors/bonnet/boot/wiper/active-aero conversion pass is claimed |
| Digital displays | Individual dashboard tests sometimes failed | `digital_gauge_adapter` exists as a bounded adapter | General source XAML/data-controller translation is not automatically complete; full infotainment/tachometer support remains open |
| Source stock physics | Display stats changed without matching stock mechanics | Stock geometry/calibration adapters, isolated engine/motor ownership, compatible native family selection | Unsupported mechanics stay native or refuse; exact FH6 handling is not guaranteed |
| PI/class | Semantic classes differed and owned PI differed from catalogue | `vehicle_stats` semantic mapping and provenance diagnostics | Owned runtime recalculation remains unmodelled; no arbitrary per-car PI fixes |
| Category/division | Numeric source bucket IDs/donor labels were copied | `vehicle_category.adapt` uses source/native localized hierarchy | Missing locales/unmatched semantics are reported native retention, not guessed numeric remapping |
| Mechanical upgrades | Donor tiers and dependencies leaked | `upgrade_adapter` translates representable compatible choices | Missing tiers, swaps and unsupported mechanics are explicit; not the entire FH6 upgrade system |
| Visual upgrades | Menu labels appeared without converted models | `automatic_visual_upgrades` and converted graph proof/whitelist | Supported graph types only; no source geometry means no invented cosmetic success |
| Factory colours | Palette/display changes had been separate repairs | Source RGB/order extraction, conditional palette handling, native solid-finish approximation | Metallic/pearl/custom finish fidelity not complete |
| Vinyl/masks | Atlas/projector layouts differed | `livery_adapter` with supported layouts and explicit empty-mask approximation | Unknown layouts refuse/report; source livery parity not claimed |
| Thumbnails/logos | Files/encoding/IDs differed | Optional thumbnail adapter and manufacturer registration; native templates/recipient IDs | External source archives required; rendering still tested by user |
| Audio | Source banks unavailable | Deterministic compatible native sound-bank approximation | Source engine acoustics are approximated, not ported |
| Archive packaging | Loose/source assets passed parsers but ZIPs were not visible correctly | `asset_package.finalize` plus recipient `zip_manifest` registration | New runtime acceptance remains required; no claim this alone explains every geometry symptom |

The normal source-wheel build does not read the private exact-source wheel cache. The older cache/reuse modules remain historical API/test evidence. The FH5 GUI request no longer selects a named private donor profile; its generic name/make heuristic remains explicitly experimental and is not a substitute for structural FH5 donor matching.

## 4. ZIP-manifest correction adapted from the J-drive implementation

`zip_manifest.py` was reviewed and adapted from `J:\DS OC FP\ForzaPort\app`. Its unit tests were made synthetic; local paths and a real-car-only test were removed. The implementation reads ZIP EOCD/central-directory records, rejects unsupported archive layouts, and produces the native `dirstart`, archive-tail `dirsize` and `direntries` metadata. A full overlay manifest preserves native and unrelated entries. Its receipt records per-entry ownership and physical destinations.

The recipient transaction now installs new car/wheel ZIPs at the manifest's supported physical paths. It refuses existing own-archive conflicts. It does not replace another native car's archive. The original native manifest stays unchanged; its overlay is updated transactionally.

Shared EN/GB ZIPs are special: the physical archive and its mediapc mirror receive identical staged bytes in the same transaction. Otherwise an override can shadow the registered archive with a different central-directory offset. Both prior copies are snapshotted/backed up; independently edited mirrors are refused rather than discarded. Setup and the GUI main flow also check active locale manifest spans and reject divergent shadow archives before runtime preparation or another build. This intentionally updates shared locale files with ownership checks; it is not a blanket restore of native archives.

Undo selects the physical locale recorded in the import receipt. It still verifies every owned name/value through `remove_strings`. A stale shadow is accepted only when it matches the journal's before-hash or a complete comparison proves it differs solely by absence of receipt-owned entries. Unrelated member bytes, names, values, namespace metadata and key order must agree. Unknown changes refuse.

Manifest-owned entries are removed only if their registered metadata still matches. Shared archive metadata is refreshed for the staged remaining strings. Database, both locale paths, manifest, assets and registry changes use the same guarded transaction/recovery journal.

## 5. Runtime requirements, current B/C comparison and update policy

Read-only comparison on 22 October found B and C byte-identical for:

- Azimuth 0.9.10: `78a5f635b3241918707b5acddeaa96bd59ccb3819490e9218ee152497ca73639`.
- Vendor TLS helper: `d92ff5c173ec42c2f371d8d28a30c5535489f7f0dffa43363860cf1fe70ee695`.
- Legacy ForzaPort custom Extra Options proxy: `dd4085d4296fafb711874c57017a152f9c4aac6c95650b584f1e3da0c5c0d25a`.
- Extra Options INI and the FH2 game executable. This does not imply databases/assets/saves are identical.

The B-drive log still reports a startup crash with these matching binaries. Thus the earlier 0.9.9 difference is historical and is not a sufficient current diagnosis.

Official upstream checks: [Azimuth](https://almost-there-games.itch.io/azimuth) still lists 0.9.10; [Extra Options](https://github.com/RokkuDayo/ForzaHorizon2_ExtraOptions/releases) lists 0.2.98, tag Azimuth_v0.9.10, source prefix `1ff0535`. The official release ZIP SHA-256 is `d3b9db715416abd8efef4048445a9edbe22d333ba0267fb48fb255dfab000c38`, verified against GitHub release metadata. Its proxy is `d372b3a331c93cbbbf984d9a3b5df63836fdfb2aee26a10660c838c4806ff3d5`; vendor TLS is unchanged. Downloaded binaries were not executed. Sources/metadata are staged under `outputs/day81-portable/upstream`.

The new standard payload is official 0.2.98, not a rebuild of the old experimental fork. The old fork remains in Git history/source for provenance. Its added folder-open routing, body-part remap and fixture steering/anti-lag hooks are not assumed to exist in official upstream. A source package compatible only because of such a hook is not universal support.

GUI conversion/Add Car checks the runtime first. Where preparation is necessary, an explicit setup confirmation authorizes one guarded transaction. It verifies the host/TLS/payload, backs up a recognized legacy proxy, enables only Global/Enabled and Files/EnableMediaOverrides, and preserves unrelated INI text/settings. Unknown proxies refuse. Existing game executables/TLS, car data and saves are not replaced by runtime setup. Its receipt can restore the previous known proxy/config; active imports/newer changes block removal. No separate manual INI-edit recipe is required.

## 6. Existing installation is preserved, not silently adopted

The Candidate 3 registry already owns its source identity; duplicate refusal is correct. Its manifest-aware receipt is not equivalent to a 0.10.1 overlay-only receipt. Earlier localization errors arose because the wrong physical file was selected.

The latest read also found a real owned-value change: the import receipt expects its original archive-derived label, while both native locale archives now contain a user-confirmed later display name. Correct path selection therefore still refuses Undo. No receipt/value was edited to force removal. Current physical locale ZIP spans match the active manifest; their stale mediapc shadows do not. These are concrete inconsistencies, but not a proven crash call-stack diagnosis.

The safe recovery boundary is unchanged: use a receipt-based operation whose owned-value/file guards pass. If a later rename has a receipt, undo that operation first. Without such provenance, stop and design an explicit audited ownership-reconciliation operation; do not delete files, restore a whole DB or weaken the string guard. This release does not silently reconcile unrecorded edits. B/C game folders and saves were not modified during this consolidation.

## 7. GUI and codebase cleanup

- `desktop.py` is now the small executable/worker entry point. `gui.py` owns the actual two-page interface.
- Main page: one source/package ZIP, one primary action, two result actions, receipt Undo/recovery and results. Roster preview, donor choice, inspect-only and multi-build diagnostics are removed from the main page.
- Settings: game folder, resource folder, source game and output folder; individual dependency paths are collapsed under Advanced. Colocated resources are discovered; settings/logs persist per Windows user.
- Builds stay staged. Export and Add Car remain explicit and distinct. Worker output feeds the bounded console; full logs are preserved. Settings changes invalidate stale successful-result buttons.
- 53 test modules were moved out of app into tests. `tests/run.py` supports targeted runs; `app/validate_all.py` and CI use the new directory. Tests no longer become application-discovery clutter.
- Historical experiment functions are not secretly replayed after GUI builds. Their purposes/limits are documented in CODEBASE_MAP and the capability matrix rather than removed without dependency evidence.

## 8. Validation and end-user acceptance

The final full synthetic suite passed 315 tests after all integration changes. Runtime/configuration/GUI refinements also pass 40 focused tests, including comment-preserving INI changes, backup/undo, ownership-guard preservation and generic FH5 matching. Build/startup/packaging checks are recorded separately in the local map. These are not conversions or installations of real vehicles.

Per the user's instruction, all further real conversions and installations are performed by the user through the GUI. No new game copy or fresh real conversion is part of this pass. No game is launched by the agent. User acceptance must cover archive visibility, loading, source geometry, wheels, interior/materials, supported controls and save/reload. A parser test, successful registration or synthetic transaction cannot certify those outcomes.

The remaining gaps above are real development work. They are not reclassified as automatic merely because an old installed fixture once looked right. No arbitrary-car, complete-animation, runtime-PI, 550-plus-roster or gameplay-ready claim is made.
