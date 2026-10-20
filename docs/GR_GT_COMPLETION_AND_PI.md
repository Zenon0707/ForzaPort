# GR GT completion and PI investigation — 20 October 2026

The latest matte wheel finish is user-confirmed. Preserve it and the working front DRL/projector split. This checkpoint is staged; no live database, executable or save was changed.

## GR GT dashboard

The source cluster had been assigned rough plastic, while its UI remained the GT86 layout. The staged pass assigns an existing native digital-gauge material and translates the source layout against controls and bindings observed in 206 native layouts. Ten FastTextBlock elements become native TextBlock elements; unsupported controls, bindings, missing storyboard targets and unsafe image references are refused. Design-only namespace attributes are removed.

All 19 required source dashboard images were converted and checked by exact BC7 tile/detile roundtrip. Speed, tachometer, fuel, gear, time, temperature and odometer bindings exist in native layouts. The source storyboards are retained. Screen fit, fonts and live updates still need gameplay confirmation.

The local 24-file package includes the dashboard and an offline database clone with supported existing upgrade tiers calibrated. Installer verification passed. This is not a complete GR GT: steering/animation retarget and unsupported source-only upgrade menus remain open. Working wheels, lamps and exhausts are preserved. The source steering wheel is rigid geometry, so its missing motion should not be attributed to unsupported skinning without further binding checks.

## PI provenance and correction

FH6 has D/C/B/A/S1/S2/R/X. FH2 has D/C/B/A/S1/S2/X plus a beyond-X R row. Matching labels alone could map ordinary FH6 R cars into that hidden FH2 band. The generic translator now identifies active bands through X and refuses an absent active semantic match. This deliberately leaves unmatched R cars for review rather than inventing a target PI.

Porsche's current catalogue row already has S1 and raw PI 0.8048940545073375, exactly matching current semantic interpolation from the source. The reported low-S2 owned rating therefore is not established as a simple catalogue-label error. No per-car correction was added.

Yaris's installed catalogue raw PI is 0.59852288, whereas current semantic interpolation yields 0.5782559324577862. This proves a policy/catalogue discrepancy; neither number establishes the correct FH2 simulated rating. User observations remain B680 catalogue versus B647 owned.

Read-only inspection of executable SHA256 `3ec04c6163fb5614e3d351ba0570d39b846041a257715d6340eceb03ccb7f0a3` found separate `Data_Car` and `Garage` ClassID/PerformanceIndex queries. Function 0x140986240 constructs a garage view with garage rating fields. 0x1402cfa50 writes computed statistics including class and PI, and calls 0x1402d0160 with car identity and installed-state data. 0x141042720 reads the class thresholds and display maxima. This supports separate cached catalogue/garage paths, but the complete physics PI algorithm and its recalculation triggers are not yet verified.

`app/pi_diagnostics.py` opens both databases read-only and records source raw/cached display PI, installed catalogue PI, proposed translated PI and explicitly supplied runtime observations separately. Runtime raw PI stays null until measured. The report never treats a display observation as an engine calculation. See `research/pi-provenance-results.json`.

All 144 Python tests pass with temporary files located inside the writable workspace. Native screen-material substitution preserves vertex and index buffers. No game launched; no game assets or third-party native DLLs are included in this repository.

## Subsequent approved installation

The user approved shipping the staged package. All 24 files installed and matched expected hashes; rollback receipt `ZZ_GRGT_Shell-1792505341211289700` is retained locally. No saves changed and no game launched. Dashboard/upgrade gameplay feedback is pending. PI catalogue corrections were not included.

Further steering audit found all 26 original rigid draws and 49,632 indexed corners retained, but every converted draw attached to static root instead of spindle/paddle bones. Source and donor spindle positions differ about 0.76 m laterally and 0.35 m longitudinally. This is a concrete ownership/pivot defect; it does not establish the complete cause of missing cockpit visibility. A bounded native steering-branch retarget and visibility audit are needed before the next animation patch. No steering files were changed during this audit.

## Runtime rejection

The user's test crashed. The entire 24-file dashboard/upgrade package was rolled back, with all pre-install hashes or file absences verified. The previous working visuals are restored. The source dashboard is not runtime-compatible merely because its controls/bindings appear in native layouts. The faulting instruction dereferences a null object at offset 0x29; the surrounding routine does not by itself establish which changed resource caused it. Isolate material, minimal native layout, source layout and upgrade changes before another combined deployment.
