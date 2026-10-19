# Native body paint assignments

October 19 player feedback: the e-tron two-speed gearbox works in game. The exterior has material/missing-surface defects. Player requested secondary body paint be merged into primary because the target editor cannot independently edit those surfaces.

## Root cause and policy

The rigid shell builder wrote `1 << materialId` into the scene material-index entry, treating its value as a material-slot mask. Native Tesla evidence contradicts that interpretation: its bumper assigns value 1 to both material names `carpiant` (material ID 0) and `sensor` (material ID 10). The corrected builder binds the actual converted material name to primary paint group 1, independent of its material ID. It does not sort material tables: native material-table order is itself unsorted, so ordering was ruled out as the cause.

A second issue is distinct: the source e-tron body has a material named `carPaint_secondary` whose shader is `Glass_LimoTint`. Shader-only preview mapping made it native clear glass even though it is a secondary body surface. `BodyPaintPolicy` recognizes only explicit secondary body-paint names (`carPaint_secondary` or `carPaint2`, allowing the documented separator/case variations) and assigns the native hood's primary paint recipe. It preserves the material ID and makes its colour draws opaque. Ordinary named windows are not relabelled; trim/carbon is not blanket-repainted.

The policy is used by PartProbe, StageShell and RepairPaint. ShellSurfacePass retrofits already installed source-shell models. Surface updates carry input scene/model hashes, use sealed delta packages and existing installer undo receipts. They do not change registration, motor, ratios or any database table.

## Installed test and checks

Installed C: test updates: e-tron (26 primary bindings, four changed payload files), GR GT (17 primary bindings, three changed payload files). The e-tron roof's two detail variants and the GR GT body model received material replacements. Other explicitly named secondary surfaces that already used the same primary recipe needed no binary model change.

C# tests confirm paint group 1 for material IDs 0, 1 and 10 and distinguish secondary paint from a window name. Repaired model vertex/index buffers remain byte-identical. Serialized scene bindings were reread and checked. Python regressions: 77 passed, including stale-input rejection and delta-update ownership. Installed archives match loose assets, backup hashes match receipts, and the live database hash is unchanged.

Rendering is pending player retest. This addresses the evidenced paint assignment and secondary-material mistakes; it does not prove that every missing panel, LOD transition, lamp or glass defect is solved. Retest bumper/body colour, roof and previously absent surfaces in the garage and while driving.
