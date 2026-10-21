# GR GT donor regression: cause, evidence and importer correction

21 October 2026. This pass is read-only against the installation. Changes are to converter code and separate staging builds; no repair/rebuild is installed, no save is opened and no game is launched.

## Finding

Donor cloning is a baseline, not a source conversion. `registration.DIRECT` clones `Data_Car_Buckets`, `CameraOverrides` and `CarExceptions`. `native_clone.build` also creates a dedicated wheel ID but copies the donor wheel assets and animation clips. `stock_adapter.choose_compatible_donor` selects by engine layout/cylinders/aspiration/timing, drive type and mass; it does not imply category, cabin or wheel compatibility.

The category bug is a missing importer stage. `vehicle_stats.FIELDS` translates showroom/engine statistics and PI; it does not translate category memberships. The pre-existing `championship_audit` only reports research candidates and was never wired into the build. Consequently the M5's Super Saloons membership survived registration. The original GT86-based GR GT also retained its donor category: Track Toys.

Some other fixes were developed after rebuild 3635 was created, and some were installed as isolated deltas rather than added to the automatic recipe. Updating importer code does not retrofit an existing installation. Generic source wheels also remain incomplete: known converted source wheels are reused only when the local exact-source-archive recipe exists. A cold installation or changed archive cannot silently inherit that proof.

## Read-only comparison

| Item | Original GR GT, 3631 `ZZ_GRGT_Shell` | BMW M5, 1388 | Rebuild, 3635 `FP_GRGT_Rebuild_67` |
|---|---|---|---|
| Category | 16 Track Toys — donor-derived | 19 Super Saloons | 19 Super Saloons — leaked donor membership |
| Stock wheel ID | 100002, dedicated imported identity | 11009 | 100006, dedicated imported identity |
| Actual wheel geometry | 56 draws / 80,580 indices | 59 draws / 84,402 indices | 56 draws / 80,580 indices; byte-identical to working original after the later installed rim repair |
| Wheel hash prefix | `c98face05b4f` | `21ff1ffe2e65` | `c98face05b4f` |
| Left seat camera (m) | (-0.380000, 0.851822, -0.289305), GT86 | (-0.397894, 0.992123, -0.311144) | (-0.408210, 0.803862, -0.493025), source anchors after later repair |
| Driver clips | 13; all byte-identical to GT86 | 13 native clips | 13; all byte-identical to M5 |
| Idle Hips constant position | (0.342888, 0.351954, -0.205814) | (-0.410265, 0.471646, -0.186417) | Same as M5 |
| Source steering pivot | (-0.407652, 0.612222, -0.155266) | Native pivot (-0.398292, 0.741613, 0.277859) | Source pivot after later native-controller repair |
| Non-stock visual menus | Source splitter and wing; hood/rear bumper/skirts stock-only | Donor front bumper and wing | Source splitter and wing; scene refs point into `source_upgrades` |

Hips values are clip-space evidence of donor retention, **not** a direct world-space pose comparison or proof that a camera delta would align the driver. The original driver was not source-retargeted either. `CameraOverrides` remains donor-derived; root-attached source locators do not convert all camera/driver dependencies.

Source GR GT has one non-stock engine and one drivetrain choice. Original GR GT exposes three engine swaps; M5 and rebuild expose one each. Equal counts do not establish equivalent source swaps. Existing matched mechanical tiers are calibrated approximations; full source engine/drivetrain swap translation is not implemented. The visual contract rejects unproven cosmetic menu branches, not every intentionally retained native mechanical feature.

## Category dependency trace

The FH6 source car is `Data_Car.Id=4221`, `MediaName=TOY_Scallop_26`:

`Data_Car.Id -> Data_Car_Buckets.CarId -> Data_Car_Buckets.CarBucket -> CarBuckets.Id`

- Source membership: bucket 37, localized **Super GT**, parent bucket 2, **GT Cars**.
- FH2 M5/rebuild membership: bucket 19, localized **Super Saloons**, parent 2, **Sports Cars**.
- Correct supported FH2 semantic destination: bucket 37, **Super GT**, parent 9, **GT Cars**.
- Source token `_&12810209389433033272` and target token `_&1206459924` use different string formats/identities. The numeric leaf ID 37 happens to coincide; the importer must not use that coincidence as its mapping policy.

`CarTypeID` is 1 for these cars and is not the division fix. `ClassID`/`PerformanceIndex` are performance ratings, also separate. `CarBuckets.Name` resolves through the English `CarBuckets.str` locale; `ParentBucketId` defines the hierarchy. `BucketHero` affects presentation/hero roles and is not portable: fresh translated memberships explicitly use 0. `Campaigns.CarBucket`, event restrictions and recommendations reference native categories; their native rows and global bucket/string tables are preserved. No source campaigns are imported or save eligibility claimed.

## Which fixes were actually integrated?

| Earlier work | Original installed repair | Automatic importer now | Remaining limitation |
|---|---|---|---|
| Matte source rims | Isolated material/stock wheel repairs, user-confirmed in game | Hash-pinned local wheel recipe added after rebuild creation; final alias/byte contract added this pass | Exact known archive only; generic raw FH6 wheel translation is still partial; new build needs runtime regression test |
| Steering geometry/controller | Original steering delta receipt `ZZ_GRGT_Shell-1792509418658360400` | `steering_animation_adapter` now orchestrates source pivot/native bind reparse and cockpit refresh | Native axes/controller approximation; independent paddles and driver reach remain open |
| Cockpit detail/materials | Multiple later cabin-only deltas | Finish translation, cockpit LOD selection and material-ID fixes run in the supported recipe | Native material approximations; complete textures/displays still missing |
| Seat camera/interaction anchors | Later rebuild locator delta, not a source driver fix | `cabin_locators` automatically transfers four supported root transforms | `CameraOverrides`, Hips, side/reach and hand clips remain donor-derived/unretargeted |
| Remove donor cosmetics | Original cleanup receipt `ZZ_GRGT_Shell-1792506766544351800` | `automatic_visual_upgrades` prunes unconverted choices and converts supported source aero | Final visual menu whitelist contract added this pass; full body-owner/kit migration unsupported |
| Source splitter and wing | Original receipt `ZZ_GRGT_Shell-1792507961084785600` | Supported source front-aero/rear-wing graph and database stages already integrated | Additional source aero fields/controllers remain unrepresented |
| Mechanical upgrade calibration | Original upgrades-only receipt `ZZ_GRGT_Shell-1792505957083467900` | `upgrade_adapter` calibrates supported existing tiers | Native swap choices/unsupported source tiers remain approximations, not full source fidelity |
| Category/division | Original was never source-correct: GT86 Track Toys survived | **New** `vehicle_category` stage resolves localized label plus ancestor labels | Missing/unsupported category locales or unmatched source categories explicitly report donor retention; ambiguity/corruption stops the build |
| Driver pose | No validated source-pose repair exists | **New explicit driver evidence/report and claim guard**, not a pose converter | Driver must remain UNIMPLEMENTED; source camera anchors cannot mark it fixed |
| Detailed lamp channels/exhaust | Earlier isolated repairs and user confirmations | Generic structural/exhaust safety and projected-beam adapters exist | Dedicated original lamp-channel patches are not a proven generic visible-lamp mapper; retain this gap rather than claiming full lighting parity |

## Correction and regression gates

The category translator reads validated FH2 LSB2 or the observed FH6 compact two-section UTF-8 locale. Source string keys must match database token identities; native token/table hashes are checked. Category labels **and their ancestor labels** must resolve uniquely. It changes only the new car's membership rows in the staged database. Unsupported cases retain donor membership with a reason; ambiguous or broken identities fail closed.

Fresh builds emit `category-report.json` and `driver-placement-report.json`. `conversion_contracts.audit` runs in installer preflight and the standalone package validator, independently of payload hash checks:

- Membership must match the semantic category report and existing native identity/hierarchy dependencies.
- A verified wheel must retain exact registered bytes across all expected own/native-named aliases; missing aliases or donor replacement is rejected. The database must also point to a unique own-car `StockWheelID`/`List_Wheels` identity, never a shared donor rim identity.
- Driver inventory and hashes must match the explicit report; claiming alignment/source accuracy or reporting it converted in coverage is rejected until a real driver-pose adapter exists.
- Non-stock cosmetic choices must equal the explicitly converted source splitter/wing whitelist across all five supported visual menu tables. An extra donor-only wing/bumper/hood/skirt choice fails validation.

Fixtures deliberately map source category 37 to native category 62 while a different native category uses 37. Other regressions cover donor membership leakage, unknown categories, ambiguous matches, hierarchy/token corruption, changed wheel geometry, missing aliases, false driver alignment and extra donor visual options.

## Evidence boundary

The original matte rims and the previously tested original lamps/exhaust have user gameplay evidence. Porsche steering also has explicit user confirmation. The later GR GT rebuild camera/steering/rim update and the fresh staged contract build have offline evidence; no new runtime confirmation is implied. Full driver pose, detailed screens, independent animations and complete source materials remain unresolved. See [sanitized comparison](../research/gr-gt-donor-regression.json), [latest tests](TEST_NOW.md) and [status](STATUS.md).


Final offline results: **236 tests, two full staged packages and the packaged-app console smoke passed**. Five controlled staged-copy mutations were rejected. The fresh database preserves all existing rows across 288 tables. Installation preservation check covers 8,185 unchanged file records and 519 unchanged critical hashes; there are no added game-root files. Staging remains distinct from installation and user gameplay confirmation.
