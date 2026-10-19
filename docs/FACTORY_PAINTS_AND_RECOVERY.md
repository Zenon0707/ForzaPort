# Factory paints, showroom statistics and EV identity repair

On 19 October 2026, the C-drive development test received e-tron, GR GT and 2023 GT3 RS factory palettes, corrected showroom metadata and the source e-tron thumbnail. The three packages contain 45 payload files, all installed and backup hashes verified. B-drive stock copy and saves were untouched. Runtime retesting remains required.

## Factory paints

The existing palette adapter was optional and had not been run for these cars. Full rigid-shell builds now require source factory-paint inputs by default: supply `--source-materials` with the source library Materials.zip. A reviewed recipe profile currently covers AUD_Etron_18, TOY_Scallop_26 and POR_911GT3RS_23. An explicit palette adapter plan remains available for other cars, including the earlier Yaris policy. Unknown policies fail closed. `--skip-factory-paints` explicitly permits donor palettes for diagnostic conversions.

The installed source palette counts are Audi 5, GR 9 and Porsche 20. Colours and order are retained; native solid/pearl finish recipes approximate the source finishes. Porsche includes repeated base colours with differing secondary trims; those secondary variants are not reproduced. Car-local Porsche paint materials are read from the source car archive. Whole-shell converted paint bindings use primary group 1; the palette builder accepts that explicit mask only when the native palette contains it. It does not blindly merge every native mask.

## Showroom information

The GR GT's stock engine family had been recalibrated, but Data_Car still held GT86 showroom values: 197 HP and 1,998 cc. The stock adapter now copies supported source cached power/torque/displacement, rating and simulation-summary fields. Engine/vehicle identity and media routing are preserved. Source class labels are matched semantically, and relative source rating is mapped into the native class band. This is an approximate native PI, not an FH2 performance simulation. Source benchmark figures must not be presented as measured FH2 performance.

## E-tron selection crash

The crash dump showed a null lookup around TorqueScale. Earlier EV stock passes had replaced isolated motor 25 with 26 and generated new motor-part IDs, despite the car already existing in the garage. The repair restores motor 25 using the recorded earlier installed database, retaining its existing component IDs. This is a plausible identity-regression repair, not a proven crash diagnosis until the existing garage car loads successfully.

The EV adapter now recalibrates an already isolated motor in place, clones only its torque curve, and preserves motor-part IDs across repeated runs. Shared motor owners are refused. The recovery audit permits only declared showroom/palette fields, the isolated historical motor repair and additive torque curves; unrelated rows and saved component IDs are checked unchanged. The historical motor's existing upgrade scalars are retained in this recovery.

## Test and undo

First select the existing e-tron from the garage. Then check its image and paints, and GR/Porsche factory colours and showroom information. Rear steering, animations and remaining lighting issues are unchanged by this repair.

Undo newest first: Porsche palette asset receipt, GR palette asset receipt, then the e-tron/database recovery receipt. Do not bypass stale-file checks. The released desktop EXE remains the earlier preview; these are development source/CLI changes.
