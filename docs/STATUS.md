# Latest checkpoint — 22 October 2026

## 0.10.2 universal-tool consolidation (current)

See [the detailed change/repair-provenance report](CONSOLIDATION_REPORT_2026-10-22.md). Candidate 3 ZIP-manifest logic is adapted into normal recipient transactions; physical locale routing, duplicate shadows and manifest refresh are now explicit. Ownership guards remain. Official Extra Options 0.2.98 is the standard payload; recognized legacy proxies/configuration can be prepared by the GUI with backup/undo. Required preparation is offered before Convert/Add Car, rather than left as manual INI edits. The UI is Convert/Settings; 53 test modules are separated into tests/. Final full synthetic suite: 315 passed; 40 focused tests also passed during refinement. No new real car conversion, game copy or live installation was performed; user GUI testing is the acceptance gate. Current B/C runtime/game-executable hashes match, so old host-version differences are no longer a sufficient crash diagnosis.

### Historical 0.10.1 checkpoint

0.10.1 private evaluation is staged in Downloads. RC1 omitted enforcement of the modified Extra Options runtime used by the working C-drive game. Its exact supported host is Azimuth 0.9.10; the clean B-drive test is 0.9.9 and has no root proxy. The new GUI prepares/undoes the pinned runtime with receipts, discovers colocated resources, and blocks Add Car when runtime/version checks fail. This is a confirmed missing dependency/environment mismatch, not a certified explanation of every crash/rendering symptom.

62 focused regressions pass. The clean-built EXE completed two fresh all-supported Porsche conversions, including one from the curated folder using only colocated conversion resources. Frozen GUI, export, isolated Add Car/undo and exported-ZIP import into a second isolated clean-native recipient pass (54 namespaces, ID2502). No manual car repair script/cache reuse, game launch or live installation was performed. **Gameplay acceptance remains outstanding.** Local bundle includes owner-supplied dependencies; the tester ZIP excludes unresolved helper/vendor/game resources. See [0.10.1](EVALUATION_0101.md) and [exact paths](LOCAL_DEVELOPMENT_MAP.md). Removed 12 reproducible PyInstaller work caches (228,296,700 bytes); working references, archives and receipts are preserved.

## Final weekly RC checkpoint

Feature work frozen. Windows 0.10.0-rc1 evaluation EXE and app-only ZIP are preserved in `outputs/ForzaPort-RC1`; matching private helper/report directories are documented in LOCAL_DEVELOPMENT_MAP. The complete 285-test suite passed once; final setup checks passed targeted regressions. The packaged GUI, conversion worker, matching helper, ZIP export, recipient Add Car, undo and simulated interrupted-operation recovery all passed on isolated fixtures. No live game, saves or installed cars were changed. External dependencies remain required; this is not a public-release-cleared bundle. See [RC instructions and blockers](RELEASE_CANDIDATE.md).

## Driver root checkpoint — 21 October 2026

The normal FH6 source-cabin pipeline now translates supported native Hips animation controls to the source `anchor_butt` bone. Four fixture passes each validate 13 clips with unrelated animation bytes preserved. 36 targeted Python regressions and one C# driver self-test pass. Camera movement is not used as driver proof. Native body orientation/scale and limb motion remain; source hand IK and runtime seating fit are unverified. Nothing installed. See the [capability matrix](CONVERSION_CAPABILITY_MATRIX.md) for the precise boundary.

## Incremental registration implementation — 21 October 2026

Normal new-car packages now use recipient-side additive deltas. Add Car rebases against the current recipient DB; shared strings and scene/upgrade IDs are rebound, and guarded row-level undo preserves later imports. Legacy repair snapshots remain exact-baseline operations. See [implementation and limits](INCREMENTAL_IMPORT.md). This supersedes older snapshot-only export/queue descriptions below. No live installation was changed.

## Implemented universal passes - 21 October 2026

0.10.0-dev1 wires dynamic source stock-wheel conversion (no private cache), audited static-skinned attachments with buffer recounting, structural donor scoring, missing manufacturer/logo registration and native-only database baselines into the normal build. The GUI adds prepared-resource checks and an isolated multi-ZIP queue. 263 Python tests passed in the last full run; 33 targeted regressions pass for this checkpoint. Two queued native-target packages pass offline; GR exhaust is no longer withheld. Yaris remains blocked by the native engine-family compatibility requirement. Independent queue packages do not implement combined batch database/install composition. No live cars were changed or installed and no new gameplay success is claimed. See the [capability matrix update](CONVERSION_CAPABILITY_MATRIX.md) for fidelity boundaries and local evidence paths.


Implementation is preserved on GitHub at `7cb56b4`; app-only packaging at `c149bee`. Honda's mixed rim/rubber material path now passes direct source-wheel geometry validation (90,183 indexed corners, zero position error); the entire Honda build and gameplay remain unvalidated. The refreshed app built from a clean committed tree passes startup, frozen worker and ZIP-content checks. It is not a self-contained public converter release. No live game installation was performed.

## Direction checkpoint - 21 October 2026

The [universal converter architecture and prioritised plan](UNIVERSAL_CONVERTER_PLAN.md) supersedes historical per-car completion priorities below. The objective is one-click general FH6-to-FH2 conversion, followed by roster-wide batch jobs. Cars are regression fixtures; every repair must become a structural rule, reusable pass and regression coverage. No permanent per-car mappings or private recipe dependencies as production substitutes. Current implementation/evidence remains in the [capability matrix](CONVERSION_CAPABILITY_MATRIX.md). This checkpoint changes documentation only; no new conversion, installation or gameplay success is claimed.


This page describes local development, not the older downloadable desktop release. Gameplay confirmations below come from the user; automated checks do not establish a runtime fix.

## Installed and waiting for gameplay feedback

- User confirmed Audi and GR GT matte-black rims work and look much better. Every nonmaterial wheel blob is byte-identical; no geometry, morph, LOD or animation edits. Prior coloured/metallic/satin attempts were not satisfactory.
- GR GT main rear bar/outline is running channel32; smaller side regions are brake0. Overlapping indicators deferred by request. Working front lamps and reverse preserved.
- Fourteen files and rollback backups verified; database unchanged. [Test details](MATTE_WHEELS_AND_REAR_REGIONS.md).

## Latest user confirmations and open problems

- GR GT front lamps now work; preserve their separate DRL15/projector17 roles.
- GR GT wheel motion and latest matte finish are user-confirmed.
- Audi glass, front lamps, two-speed EV operation and thumbnail previously passed; latest matte wheel finish is now user-confirmed.
- GR GT/Porsche corrected exhausts load/render. Porsche cockpit fidelity, complete upgrades and animations remain open.
- Yaris factory colours/vinyl/carbon and tested steering restoration remain the working baseline.
- ForzaPort is not an unattended arbitrary-car converter. Desktop UI installs/undoes sealed packages but does not build full conversions.

## Current staged GR GT work

Priority is GR GT dials, lights, upgrades and cockpit. A native-compatible source dashboard layout, 19 roundtrip-verified textures, screen material and existing-tier upgrade calibration were installed with user approval in a 24-file package. Installed hashes and rollback backups verified; gameplay confirmation pending. Steering/animation retarget and complete source-only upgrade coverage remain unfinished. Confirmed wheels and front lights are preserved. [Details](GR_GT_COMPLETION_AND_PI.md).

PI investigation is offline only. A tested guard now refuses mapping FH6 R into FH2's hidden beyond-X R band. Porsche catalogue is already S1; its reported owned S2 is a separate unresolved rating path. The PI investigation made no live DB/save writes. A separate GR GT upgrade calibration package was subsequently installed with explicit approval.

## FH5 investigation — staged only

The supplied Sesto archive parses and stages 68 models plus one scene. FH5 shadow-layout IDs and packed position transforms required explicit handling. Final geometry checks cover 1,952,787 indexed corners with zero measured position error. Materials, textures, registration, physics and animations are not yet a playable import. The supplied database output is unreadable as SQLite, with a game/decryptor documented-version mismatch. No Sesto installed. [FH5 evidence and limits](FH5_MODEL_TRIAL.md).

No game has been launched by the agent. Original FH5 files and the clean B-drive FH2 copy remain untouched. Game assets, decrypted database contents and keys are not committed.

Steering diagnosis: all 26 GR GT wheel/paddle draws (49,632 indexed corners) survived but are bound to static root. Source/native steering pivots differ about 0.76 m laterally. No steering patch installed; native-controller retarget and visibility checks remain pending. See `research/gr-gt-steering-binding-results.json`.

## Runtime rejection and rollback

The GR GT dashboard/upgrade test crashed at game+0x155b88b (null read at 0x29). The complete 24-file package was rolled back and every original hash/absence verified. Prior wheels/lights/exhaust baseline restored; saves untouched. Dashboard remains failed and quarantined pending isolated tests. See `research/gr-gt-dashboard-crash-results.json`. Offline schema and texture checks did not establish runtime compatibility.

Before public release, require a focused code review and cleanup of conversion boundaries, error handling, provenance, dependency licensing, packaging and meaningful regression tests. Prototype scripts should remain outside the supported application path; release validation must distinguish structural checks from gameplay-confirmed behavior.

## Current isolated test: GR GT upgrades only

User requested smaller imports after the dashboard crash. Installed only the upgrade-calibration database (one payload); all 23 visual file states from before the failed dashboard test were reverified unchanged. The audit identifies 12 changed rows across antisway front/rear, engine camshaft, spring/damper and tyre compound tables. Existing supported choices only; runtime test pending. Rollback receipt `ZZ_GRGT_Shell-1792505957083467900`. No dashboard/material/model/animation changes included. See `research/gr-gt-upgrades-only-results.json`.

## GR GT donor visual-upgrade audit

Read-only comparison found 25 existing visual choices: five stock choices and 20 non-stock donor choices lacking converted-geometry proof. Source GR GT offers race front aero and rear wing; hood, rear bumper and side skirt are stock-only in the source tables. A generic tested planner now distinguishes explicit converted-part proof from matching level/manufacturer labels. It does not delete installed selection IDs or write the database. Menu/conditional-scene migration remains staged work; current installed build is still upgrades-only. See `research/gr-gt-visual-upgrade-plan.json`.

## Installed GR GT visual menu cleanup

With user approval, removed 20 unconverted donor visual database choices and 19 corresponding conditional scene branches. Exact row-removal audit and 151 Python tests pass; a three-file rollback receipt is retained as `ZZ_GRGT_Shell-1792506766544351800`. Working stock shell and mechanical calibration preserved. Source race front aero/rear wing are not yet imported. Existing saves were not edited or migrated. Runtime feedback pending.

A separate three-file minimal native display test is staged and passes structural verification. It uses native text/config controls without source images/storyboards and does not change the database. Not installed so menu cleanup can be tested independently.

## Source GR GT aero now installed

Source race front splitter and rear wing are installed as selectable source geometry, with two fresh upgrade IDs and two isolated aero dependencies. Three models cover 181,056 indexed corners with zero measured source/target rest-position error. Six payload files and rollback receipt `ZZ_GRGT_Shell-1792507961084785600` verified. Native material recipes remain approximate; gameplay feedback pending. Confirmed wheels, lamps and exhaust remain unchanged; no dashboard patch included.

The converter now has an automatic supported front-aero/rear-wing pipeline and an `--all-supported` developer recipe. It orchestrates existing shell/cabin, stock physics/power/gears/PI, beam-colour, audio, mechanical upgrades, factory paints and vinyl adapters, and emits per-feature coverage including explicit missing steps. A standalone automatic GR GT visual-upgrade smoke run passed; the entire all-supported recipe is not yet end-to-end validated. Case-insensitive body-owner discovery fixes missing CarBodyID inventory. 161 Python tests pass. See `AUTOMATIC_CONVERSION_PIPELINE.md`.

## GR GT steering recovery test installed

Six asset files installed and hash-verified with receipt `ZZ_GRGT_Shell-1792509418658360400`. All 26 rigid wheel/paddle draws now follow the native spindle at the source pivot. 49,632 indexed rest positions verified within 0.00001 m; native steering axes retained. Only three typed native GR2 fields changed and reparse matrix error is 2e-7. No database, dashboard, wheel-rim, lighting or source aero changes. Runtime visibility, rotation direction and range need testing; independent paddles and driver IK remain unresolved.

169 Python tests pass. Source body-graph validation now uses explicit selection-ID to body-owner-ID mapping; three Yaris bodies and 18 body/category states validated. Full target body/physics migration remains unimplemented. The automatic visual importer stops before target mutation on multi-body source cars rather than treating a kit as wing-only aero.

## Workshop frontend and FH5 KITT checkpoint

A new local Windows EXE preview now provides guided archive inspection and supported FH6 package-build forms, native donor selection, saved setups, feature reports and separate verify/install/undo controls. Background workers function in the packaged EXE; UI startup, KITT inspection and nested native-registration worker tests passed. 175 Python tests pass. The public release remains the older desktop preview; the source checkout requires separately prepared conversion resources. See `WORKSHOP_FRONTEND.md`.

FH5 KITT archive: 129 models and one scene convert; 2,556,657 indexed rest positions verified with zero error. Scanner models exposed shared packed positions with different per-draw transforms; split streams now preserve their geometry. Source has 13 animation clips and 24 interior models. No KITT installed. The FH5 database is unavailable, and animation compression format4 currently fails decoding. The staged donor scaffold is not a playable completed conversion. See `research/fh5-kitt-trial-results.json`.


## Roster-first workshop and FH5 animation decoding

The local v2 workshop defaults to Roster, provides a prominent Port roster readiness action, and moves conversion resources and advanced identity/output controls into Settings. Single-car ZIP selection suggests a name and allocates a fresh build path. Bulk roster conversion remains incomplete: the button explicitly reports this rather than invoking the single-car installer repeatedly against conflicting database baselines.

Offline KITT animation investigation successfully decoded the BitKnit2 skeleton using a locally compiled MIT pybg3 reference decoder: 95 bones parse. All 13 uncompressed motion clips parse, yielding 38 transform tracks. These are decode/parse results, not proof of FH2 playback. Bone retargeting and controller semantics remain. The previous inference that the clips themselves needed BitKnit decoding was incorrect; their sections use compression 0. No game assets, decoder binaries or third-party source were added to this repository.

175 regression tests and source/frozen UI startup passed. Local EXE: outputs/ForzaPort-Workshop-v2/ForzaPort.exe. No game launched or live installation changed.


## KITT driving-test addition installed

KITT is now a separate Pontiac test car, ID 3634, with 75 source stock model entries / 22 cabin models and 1,344,852 source-equivalent indexed corners. Native doors, pop-ups, steering and wipers are retargeted at source pivots; 12 constant-position animation keys were patched with unchanged rotations/scales. Source thumbnail, black factory paint and two source textures converted. 440 installed payload hashes verified; receipt `ZZ_KITT_82-1792522224961620100`. 179 tests and sealed-package audit pass. No game launched; driving and animation behavior await user feedback.

Donor wheels/physics/audio/mechanical upgrades/collision/driver/cameras remain explicitly retained. Scanner sequence, pursuit mode and complete KITT dashboard are unfinished. See [KITT test details](FH5_KITT_DRIVING_TEST.md), [results](../research/fh5-kitt-driving-test-results.json) and [current GR GT priorities](GR_GT_REMAINING_WORK.md). FH6 remains the main priority. GR GT source/live stock mass and centre of mass match on a fresh read-only audit (1,725 kg / 45% front); the failed combined dashboard has not been reinstalled.


## Single-car app, KITT feedback repair and staged GR GT rebuild

User confirmed KITT drives and pop-ups work. A 25-file KITT asset-only repair is installed with receipt `ZZ_KITT_82-1792524105278232900`: more specific interior plastics, native plate-face approximation and explicit conventional lamp states. Geometry/layout/skeleton/morph data are byte-exact for all 42 repair candidates. No wheel, animation, physics or database edits. Rendering feedback is pending; plate lettering and full KITT dashboard remain unresolved.

Scanner research identifies eight source function12 emitter groups with property 0x1364DE85 masks 2,4,...256, and no separate scanner clip in the supplied archive. Pursuit has alternate body geometry plus air-brake/vent clips. Neither special controller is implemented.

GR GT source and installed spindle are both X=-0.4076521; original donor spindle was X=+0.3537534. The source wheel side is preserved; cockpit camera/driver placement still needs coordinated retargeting. A fresh all-supported GR GT build completed and passed package validation in staging using native BMW M5 engine-family compatibility. It is not installed and still reports missing driver, mirrors, animations and displays. Existing tested GR GT assets remain live.

Rebuild corrections: choose donors from the immutable native catalogue rather than imported cars; use a verified native front-mask tiling template when a donor has no wing mask, with source pixel roundtrip checks; retain native projected beams explicitly when a valid profile cannot be matched. Malformed data still fails.

The local app defaults to Single car, supports experimental FH5 donor-based builds, and separates Build / Export / Install. Input changes invalidate previous install targets. Known donor profiles override ambiguous name matches. Shared local settings load beside the EXE. Application profiles are packaged. All backend subprocess calls now use CREATE_NO_WINDOW after the report of flashing dotnet windows.

189 regressions and two sealed-package audits pass. Packaged FH5 build and export passed; quiet startup, real .NET inspection and export passed. No game launched. Current local EXE: outputs/ForzaPort-SingleCar-Quiet/ForzaPort.exe. Public release remains older. See [frontend guide](WORKSHOP_FRONTEND.md) and [evidence](../research/single-car-and-kitt-feedback-results.json).


## Native material library pass and fresh GR GT test installed

The fresh all-supported GR GT is installed as a separate addition: `FP_GRGT_Rebuild_67`, car 3635, displayed as `2025 GR GT Prototype [rebuild test]`. Existing GR GT is preserved. All 603 payload hashes and the complete archive/loose asset set were verified. This is an experimental rebuild, not a completed car: driver placement, displays, complete light/animation mapping and material fidelity still need work.

FH5 material selection now searches the full native library after checking donor recipes, preferring one basematerials recipe and refusing ambiguous/research-only matches. This allows native leather/fabric/detail recipes previously replaced by generic plastic. An isolated KITT repair changes 22 passive material assignments across 12 cabin models; every nonmaterial blob is byte-exact. Thirteen installed payload files include the rebuilt own archive. Working pop-ups, lights, glass, wheels, controller and animation files were preserved. In-game appearance needs feedback; newer source tint semantics remain unresolved and were not guessed.

Animation diagnostics now list source clips and moving source bones absent from the native rig. KITT has 13 clips and 12 unmatched moving-bone names. This exposes pending retarget work; it does not enable scanner, pursuit or arbitrary source animations.

189 Python regressions and native material lookup guard tests pass. Installer delta validation and installed merged archive/loose audits pass. The standalone full-package validator rejects a delta-only package because it expects a complete loose asset set; this is a validator scope limitation, not a passing full-package audit. No game launched. The Single car page now uses clearer Pick / Convert / Export-or-install wording and explains the base car.


## Source cabin texture semantics, finishes and cockpit detail — 21 October 2026

Installed reversible asset-only cabin updates for KITT (3634), the separate GR GT rebuild (3635), and GT3 RS (3633). Original GR GT is untouched. KITT now has six roundtrip-verified source cabin textures, including embossed diffuse/normal/opacity/gloss maps; its material-only stage covers 110 assignments across 17 models with all nonmaterial blobs byte-exact. Native recipe defaults are loaded before binding textures; explicit source diffuse/normal/alpha/gloss semantic pairs replace earlier filename-only transfer gaps. Source colour-group tints map only to supported diffuse-colour fields, preserving opacity and reflection fields.

GR GT rebuild has 31 source plastic-tint assignments across 11 models; GT3 RS has 47 across 16. These are native smooth-coloured-plastic approximations, not complete PBR roughness/detail translation. Source carpaint, glass, wheels, exterior and emissive controllers are excluded from this FH6 pass.

Dedicated high-detail cockpit variants add 16 KITT, 11 GR GT and 16 Porsche scene instances. The aggregate low-detail interior loses only cockpit draw groups; exterior/AI LODs are preserved. Variant geometry buffers, rig and materials are exact; only mesh LOD selection, mesh-count headers and cockpit references change. Animation clips are untouched. This improves cabin detail availability and preserves existing animation bindings; scanner/pursuit, full source controller playback, digital dashboards and driver IK remain open.

Updates contain 39 / 24 / 35 payload files respectively, with rollback receipts, current-baseline checks, merged archive/loose-byte audits and installed hash verification. No game launched. Rendering, colour appearance and cockpit transitions need user testing.

The fresh automatic FH5 KITT build also passes complete package validation with the new texture and cockpit steps; that validation-only addition is not installed. 193 Python regressions and native semantic/LOD/recipe guard tests pass. FH6 source-cabin builds now run the tint and cockpit adapters automatically. A fresh full all-supported GR GT build also completed, passed installer preflight and complete package validation, and remains staged only.

[Portable export requirements](PORTABLE_EXPORT_PLAN.md) are recorded; recipient-side ID allocation/registration is not implemented. Current exports remain baseline-specific.

A final KITT neutral-modulation correction updates two material-only models (original dashboard and its cockpit variant), removing a native recipe's green preview tint from source diffuse maps. The own archive was rebuilt and final installed archive/loose hashes rechecked for all three cars. The final automatic KITT build passes full package validation and remains staged only. Current local app: `outputs/ForzaPort-SingleCar-Cabin/ForzaPort.exe`; settings point to the updated local tool.


## User feedback correction: material bindings, steering and rebuild identity

User screenshots reject the previous cabin pass as a visual fix. KITT remains a black void and Porsche still lacks interior detail. Read-only source/live inspection found KITT source meshes use many different material IDs, while every converted colour mesh referenced 0. Material-table existence, geometry equality and installed hash checks did not detect this. The converter now restores source draw IDs with ordered draw/index-count correspondence guards and asserts ID equality after serialization. A native regression check covers the collapse.

Installed a cabin-only correction for 318 draw assignments across 32 KITT models; geometry, material tables and animation files are preserved. The converter fix applies to future whole FH5 conversions, while the live repair deliberately leaves confirmed exterior assets alone.

Audi wheel omission traced to its 14 skinned draws. Explicit bind-pose conversion now adds the source wheel and binds it to the native steering controller. Porsche's 22 wheel draws were similarly rebound. Rest geometry errors are 1.72e-7 m / 1.23e-7 m, and native GR2 binds reparse within 2.4e-7 matrix error. Cockpit variants and required native aliases were included. These are partial native-controller approximations; rotation direction/range, driver hands and independent paddles require testing. The automatic source-cabin pipeline includes this adapter.

The second GR GT was present as car 3635 with a BMW donor thumbnail. It now has the red GR GT image and distinct **GR GT REBUILD TEST** label; no registration or save changes were needed.

Cleanup: automatic approval review rejected deleting 84 whole test folders because obsolescence/rollback safety was insufficiently proven. That deletion was not executed. A narrower cleanup removed 861 files only after SHA-256 matched preserved live/rollback/tool copies and both copies were rehashed before each removal, reclaiming 2,890,171,319 bytes (2.69 GiB). Unique files and all installation rollback backups remain. Small reports/code from the proposed folders were archived locally before cleanup.

[What to test now](TEST_NOW.md). Native material regression, Python checks and a fresh full FH5 build pass offline. New GitHub landing page distinguishes the local single-car app from the older public release and links guides, validation and portable-export limits.


## Return feedback: preserve Porsche steering; remove GR GT donor carry-over

User confirms Porsche steering works and looks good. KITT cockpit partly renders after material-ID restoration; remaining textures are unresolved. GR GT rebuild is visible but retains M5 rims, driver placement and missing digital displays.

Fetched and fast-forwarded the user-added JSON digest tool before continuing. Used it to summarize conversion coverage and test reports without dumping their complete JSON.

Installed two scoped GR GT rebuild repairs with verified rollback receipts and installed hashes: (1) the original GR GT's user-confirmed native-format matte/source rim, byte-identical, after all used bone world transforms matched; (2) source steering pivot and cockpit copy with reparsed native bind, plus source dashboard/seat-camera/steering locators. Steering rest error is 1.41e-7 m. Four locator transforms change; native GUIDs and unrelated locators remain unchanged. No database/save writes or game launch.

Driver Hips and hands remain donor-derived: source seat cameras were about 19 cm below and 18 cm behind the M5 locations, but moving cameras alone is not driver retargeting. Source digital gauge and infotainment/controller conversion remain open; the earlier failed combined dashboard package remains quarantined. Porsche was not modified in this follow-up.

Automatic FH6 source-cabin builds now stage those bounded source locator transforms and refresh an existing cockpit steering copy after retargeting. A fresh all-supported GR GT build passes installer preflight; it is validation-only and not installed. The explicit wheel-reuse helper is a guarded repair path, not generic raw-wheel conversion. 206 Python tests pass. The refreshed local Feedback app passes UI launch-and-close smoke validation; it still needs locally prepared conversion dependencies.


## App feedback, repeatable wheel reuse and Chat mode handoff

The user-provided JSON digest now lives in `app/json_digest.py`, shared by the desktop and compatible `tools/json_digest.py` CLI wrapper. `build_feedback.py` owns bounded result summaries and full-log retention outside sealed packages. The UI reports available phase artifacts while running, then puts wheels, driver placement, displays and animations first. Worker output no longer dumps thousands of JSON lines into the bottom console. Full `.log` and `.summary.txt` files remain beside the build; installer/export logs use the local ForzaPort Logs folder.

Generic wheel and driver gaps are explicit in feature coverage. Source cockpit locators do not mark driver clips converted. A local hash-pinned wheel recipe stores the already user-confirmed original GR GT matte rim; a fresh complete FH6 conversion automatically reused its 56 draws with geometry unchanged after used-bone checks. Aliases must agree and a bad cache fails closed. This is reproducible known-source repair reuse, not arbitrary raw FH6 wheel conversion. Unknown archives retain donor wheels and report that fact.

218 Python regressions and two full staged packages pass. The rebuilt local Feedback app passes UI launch-and-close smoke validation. The new cache demonstration car remains staged only, with no database/save install in this pass. Existing installed test cars are preserved.

Repository cleanup removes duplicated digest implementation, separates build presentation from UI/process orchestration, repairs a malformed visible validation message and provides a current documentation index/contribution guide. A broad native-wrapper/orchestrator rewrite is still future work, not silently bundled with compatibility repairs. [Chat mode's local map](LOCAL_DEVELOPMENT_MAP.md) records exact PC paths, current tools/app, backups, cache ownership, script order and evidence limits.


## Donor category regression audit and source-aware build contracts

User requested read-only comparison and an importer correction, not another live patch. Installation snapshot checks preserve 8,185 files (metadata plus 519 critical hashes), all installed cars, receipts and backups. No game launch/install/save changes.

The exact classification path is `Data_Car.Id -> Data_Car_Buckets.CarId/CarBucket -> CarBuckets.Id/Name/ParentBucketId`. Source GR GT is Super GT under GT Cars. Original GR GT inherited GT86 Track Toys (16); M5 and rebuild retain Super Saloons (19). Correct supported native category is Super GT (37), parent GT Cars (9). Source bucket 37 and parent 2 are not portable numeric identities; source/native string formats and tokens differ. The new importer stage matches localized labels plus ancestor labels, validates identities and hierarchy, and modifies only fresh staged memberships. Unsupported mappings explicitly retain donor membership; ambiguous/corrupt identity mappings fail closed.

Read-only asset audit confirms current rebuilt rims are already byte-identical to the original repaired wheel (56 draws / 80,580 indices), distinct from M5's 59-draw wheel. Rebuild steering/camera anchors were repaired later and source pivot is present. But all 13 rebuilt driver clips remain identical to M5; all 13 original clips remain identical to GT86. No source driver-pose fix was lost: no such validated converter exists yet. Source splitter/wing branches are present; native mechanical swaps remain approximations.

`conversion_contracts` independently validates final category membership/dependencies, verified wheel hashes/alias inventory, explicit unretargeted driver evidence and the converted cosmetic-choice whitelist during package validation and installer preflight. Tests reject source category 37 being copied numerically when native semantic target is 62, donor Super Saloons leakage, substituted M5 wheel geometry, missing aliases, camera-only alignment claims and unproven donor visual branches.

236 tests, two complete staged packages and frozen-app console smoke pass. Five mutations of staged copies were correctly rejected. Existing database rows across 288 tables are unchanged in the fresh staged database. The GR GT fresh final remains staged only. New packaged app is staged separately at `outputs/ForzaPort-SingleCar-CategoryRegression/ForzaPort.exe`; earlier app and game test targets remain untouched. [Detailed cause/fix matrix](GR_GT_DONOR_REGRESSION.md) separates installed deltas, generic adapters, missing features and runtime evidence.
