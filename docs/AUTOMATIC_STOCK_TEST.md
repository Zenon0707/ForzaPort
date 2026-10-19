# Three-car automatic stock test (19 October 2026)

This note records the staging pass. Its resulting packages are now installed in the development C-drive test copy; see [current tests](CURRENT_TESTS.md). No game was launched automatically. The stock B-drive installation is untouched. These features currently use the CLI; this does not add whole-roster conversion to the desktop UI.

## Reproducible pipeline

`convert_car.py --auto-stock --auto-audio --rigid-shell --source-cabin` was exercised on source `POR_911GT3RS_23` (2023 Porsche 911 GT3 RS, source ID 3781). The compatible native donor is the 2012 GT3 RS. The fresh identity is `ZZ_GT3RS_23`. Native running gear, animation rig, some material assets and thumbnails remain approximations. The rigid source body/cabin assembly is not a complete animated source-car conversion.

`prepare_existing_stock.py` applies explicit source:installed identity pairs to a copy of a fresh import package. This stages the e-tron and GR GT updates in the same database transaction as the Porsche import. It never installs. An incomplete build remains blocked. The existing-car update report is in package metadata.

The GR GT's GT86 test engine family is incompatible with a V8. `stock_family.py` first clones an isolated compatible native twin-turbo V8 family (BMW M5), preserving all original engine rows. Source stock calibration is then applied. Native upgraded engine tiers and swaps remain approximations. Native layout/cylinder/aspiration/timing matching is required.

## Mass and calibration

| Source | Mass | Front fraction | Forward gears | Stock gearbox shift time |
| --- | ---: | ---: | ---: | ---: |
| 2023 GT3 RS | 1450 kg | 0.39 | 7 | 0.04 s |
| RS e-tron GT | 2347 kg | 0.50 | 2 | 0.02 s |
| GR GT Prototype | 1725 kg | 0.45 | 8 | 0.02 s |

Both Data_Car mass/distribution and List_UpgradeCarBodyWeight stock Mass/InitialMass/CMHeight/CMBackFront/CMLeftRight and inertia block dimensions are copied. Updating display values alone was insufficient. Upgraded weight stages remain native. These are source database endpoints, not verified real-world handling or final effective mass with every upgrade installed.

The e-tron already had a 0.02 s transmission shift but retained Tesla stock clutch timing of 0.10/0.20 s. The adapter now copies 0.01/0.01 s source stock clutch timings. This is a candidate fix for the reported pause. Native ClutchMaxTorque is retained: source ClutchFriction is a different quantity. Source RequiresClutchWhenShifting has no matching native database field and is reported unsupported. Test a stock transmission/clutch first.

Stock dimensions, wheelbase, tracks and tyre dimensions are imported. This does not retarget the whole articulation/animation skeleton or prove tyre contact behavior.

## Audio

`--auto-audio` and `stock_audio.py` choose only native PG banks present in the installation. Matching considers compatible layout/cylinders, exact media/family, aspiration and named displacement. The three staged choices are POR_911GT3RS_12, TES_ModelS_14 (motor retained) and AUD_RS7TF_13 (4.0L V8 twin turbo). Bank hashes are build dependencies. No source audio is decrypted or uploaded. Sound quality/routing remains untested.

## Spacers and rear steering

CarTrackOffsets overrides are copied per car; missing source overrides become explicit zeros, preventing donor offsets from leaking through. Separate front/rear FH6 spacer levels are recorded but not installed as selectable FH2 upgrades. FH2 lacks those source tables/menu types; flattening them into one override would not preserve the feature.

FH6 source stock profiles include Modern rear steering for the e-tron and Race rear steering for the GT3 RS; GR GT has no stock profile. The source 918 also has a profile. The native FH2 database has neither List_RearSteeringSettings nor its suspension link. The user's FH2 918 test showed no visible rear steering. Backend support is unconfirmed, not disproven; no emulation or handling compensation is silently applied.

## Visual follow-up candidates

The user confirmed rear/brake projection and indicators. Front lamp appearance/projection, centre lightbar and grazing-angle rear glass still need work.

A separate e-tron candidate removes one unsupported demister overlay draw, substitutes clear outer lamp covers and experiments with native lamp channels 17/37 for previously unmapped source states. Projected headlight beams are not fixed by this candidate. Vertex/index buffers round-trip unchanged; omitted overlay draws are explicitly reported. These mappings are experimental and must not be treated as general source semantics.

The currently installed wheel mesh was checked against every indexed source Audi triangle corner: 82,767 corners, maximum position error zero. Its Tesla filename is a retained alias, not evidence that the geometry is Tesla. Materials and blur adaptation are still approximate. A separate static-wheel candidate removes 18 unsupported blur proxy draws (33 remain) and synchronizes own aliases/archive; it may look too sharp while rotating. Exact source wheel finishes/texture behavior remain unresolved.

The Audi steering-wheel skin buffers contain half-float pairs consistent with weight 1.0 and bone indices 27/28/29: spindle and two paddle children. This is promising for rigid conversion with fixed paddles, but coordinate space, referenced-vertex indexing and native steering attachment still require proof. It remains withheld. Arbitrary removal of skin weights is not a validated fix.

## Validation

104 automated tests and a complete sealed-package audit pass. The fresh Porsche test exposed stock-wheel naming and combustion-owner preservation bugs; both are corrected, with owner preservation covered by regression tests. A database-wide audit proves all unrelated original rows remain unchanged. Source mass/centre-of-mass, gear counts/ratios and shift-time endpoints were checked against all three staged cars. Live database hash remained unchanged throughout staging. In-game rendering, sound, handling and shift validation remain pending.
