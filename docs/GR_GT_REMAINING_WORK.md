> Original GR GT and **GR GT REBUILD TEST** are separate additions. For the latest rebuild changes and remaining driver/display gaps, see [TEST_NOW](TEST_NOW.md). This checklist predates that follow-up.

# GR GT remaining work — 20 October 2026

FH6 remains the main target. KITT is a bounded FH5 driving/animation experiment, not a replacement for that work.

| Area | Evidence now | Remaining work |
|---|---|---|
| Body, wheels, exhaust | User confirmed body, matte wheels and corrected exhaust load/render | Preserve these baselines; verify source aero choices after latest install |
| Front lamps and reverse | User confirmed front projectors/DRLs and reverse | Regression testing after any animation/material changes |
| Rear lamps | Running/brake regions reassigned after user feedback | Confirm side brake regions and whether the main bar still flickers at speed; overlapping indicators deferred at user request |
| Steering and moving parts | Isolated steering recovery installed: 26 wheel/paddle draws and 49,632 corners preserved | User confirmation of visibility, direction and travel; independent paddles, wipers and other supported moving parts remain |
| Driver and cockpit | Source rigid cabin exists | Source seat/driver/hand placement, camera fit, interior visibility and LOD validation; mirrors need validated render bindings |
| Displays | Combined source dashboard/upgrade test crashed and was rolled back | Rebuild minimal native display test against current assets; test alone; then speed/RPM/gear and remaining readouts. Failed source dashboard stays quarantined |
| Mechanical upgrades | Existing compatible donor tiers calibrated in isolated database test | Complete source-to-target dependency/physics translation and menu validation; compatibility is not source fidelity |
| Visual upgrades | Unconverted donor menu options removed; source race splitter and wing installed | User confirmation of both source choices. GR GT source hood/rear bumper/skirts are stock-only; do not restore unrelated GT86 options |
| Stock physics and mass | Read-only source/live audit matches 1,725 kg, 45% front, CM height 0.4289 m and lateral centre 0.5 | Continue per-build mass/provenance checks; validate handling in game. Four-wheel steering support is still unproven |
| PI/class | Semantic catalogue mapping exists | Resolve catalogue versus owned/runtime rating and upgrade recalculation generically, offline first; no save edits |
| Paint, vinyl and material fidelity | Adapters and tested examples exist | Verify complete GR GT factory finishes, vinyl/carbon masks, source-specific surfaces and mirrors; generic native materials remain approximations |
| Automatic build | Supported adapters orchestrated | Full fresh-car end-to-end test, accurate coverage reports, broader source visual graphs, dependency packaging and code review before release |

## Order of work

1. Confirm current GR GT steering/source aero and rear brake regions without disturbing confirmed wheels/exhaust/front lamps.
2. Isolate and finish the native dashboard. The previous combined failure is not a validated dashboard implementation.
3. Driver placement, hands/cameras, remaining moving parts and cockpit LODs.
4. Complete and verify source mechanical upgrades, then revisit PI/runtime calibration.
5. Fresh automatic rebuild to prove the converter reproduces the verified result.

KITT has supplied a reusable native constant-position animation adapter: typed bounds and original values are checked, rotation/scale curves are preserved and results are reparsed. That can help FH6 native-controller retargeting. It does not prove arbitrary FH6 source clips or controllers are compatible.
