# Current test pass — 22 October 2026

**Current workflow is 0.10.2**, documented in [the consolidation report](CONSOLIDATION_REPORT_2026-10-22.md). All new real conversions and installations are user GUI operations. Select a ZIP, Convert, then Export/Add. Required official runtime/INI preparation is offered with confirmation/backups. Existing Candidate 3 receipt strings have been renamed outside its original receipt; guarded Undo remains blocked until matching receipt provenance/reconciliation exists. Do not delete that import, edit receipt expectations or restore a whole database to force a new test. The 0.10.1 and installed-fixture notes below are historical.

For fresh converter acceptance use Downloads/ForzaPort-0.10.1-Private-Evaluation/App/ForzaPort.exe and the exact supported **Azimuth 0.9.10** environment. Prepare FH2 runtime and Check conversion setup in Settings; the current B-drive 0.9.9 executable is refused. Fresh frozen Porsche conversion/export/isolated import/undo pass offline, but body identity, rim size/motion and gameplay still need user acceptance with the runtime active. No new car was installed into a live game by this checkpoint. The fixture repair table below describes the older C-drive installation, not proof that the new converter passes gameplay.

## Scope of fixture testing

The [universal converter plan](UNIVERSAL_CONVERTER_PLAN.md) governs new work. This page records existing installed fixtures and approved test targets; it is not a per-car completion roadmap or authorisation for another install. Feed each discovered defect into a generic pass and regression test. See the [capability matrix](CONVERSION_CAPABILITY_MATRIX.md) for separate offline/gameplay evidence.


These repairs are installed in the local development installation. No game was launched by the agent. Restart FH2 before checking them. Existing car IDs are retained.

| Car | Check now | Still unresolved |
|---|---|---|
| KITT | Cabin surfaces and labels after restoring 318 source draw/material assignments across 32 original/cockpit models | Full source material fidelity, scanner, pursuit, digital controls |
| GT3 RS | Steering now user-confirmed working; preserve this baseline | Dial textures/controllers, complete cabin materials and driver alignment |
| RS e-tron GT | Previously omitted wheel should now have a source model and native steering binding | Hand alignment, independent paddles, complete source skin animation |
| GR GT rebuild | **GR GT REBUILD TEST**: source matte rims reused from the working original; source steering pivot/cockpit camera anchors installed | Driver Hips/hands remain M5-derived; tachometer and infotainment need separate conversion. Original GR GT preserved |

The Porsche cabin is using source model references. Its generic finishes and missing display detail can make it look older; that is not resolved by LOD changes alone. KITT's previously valid geometry/material-table audits missed a critical issue: converted colour meshes all referenced material 0. Source-to-draw ID equality is now checked after serialization.

Porsche and Audi steering rest geometry error is below 0.000001 m; native bind files were reparsed and all installed payload hashes verified. These offline properties do not prove steering direction/range or rendered appearance.

A separate full automatic KITT build proves the material-binding fix is reproduced by the converter. Source-cabin FH6 builds now include a native-steering adapter and explicitly report partial animation support. Recipient-side portable registration remains planned work.

Latest feedback: Porsche steering works and looks good; KITT cockpit now partly renders but still misses textures. The GR GT rebuild retained M5 wheel geometry and cockpit locators. Its rim repair copies the known working converted wheel byte for byte after used-bone world-transform checks. Four source root-attached locators replace only their native transform fields, preserving GUIDs and unrelated anchors. This camera correction does not retarget the driver animation.

The source-cabin converter now performs this locator step automatically; a fresh all-supported GR GT staging build completed with it. Wheel reuse is an explicit repair helper, not a claim that generic FH6 wheel conversion is finished.


The refreshed Feedback app now shows compact build results and keeps full logs beside each build. The known GR GT wheel repair was reproduced automatically in a fresh validation-only build using a local exact-source recipe. This follow-up does not install another GR GT or change the current gameplay test target. Driver animation remains unresolved; do not mistake source camera anchors for retargeted Hips/hands. See [local paths and script order](LOCAL_DEVELOPMENT_MAP.md).


Category audit follow-up: no new game installation was authorized or performed. Installed rebuild 3635 still has its existing Super Saloons membership. The generic importer now produces Super GT through validated source/native category semantics in a separate staged build. Original GR GT's Track Toys is also donor-derived, not the source category. [Read the comparison and repair provenance](GR_GT_DONOR_REGRESSION.md) before approving a future install; driver clips remain unretargeted.
