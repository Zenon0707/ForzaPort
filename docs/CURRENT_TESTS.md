# Current development tests

On 19 October 2026, the development C-drive test installation received the 2023 Porsche 911 GT3 RS import, e-tron/GR GT stock geometry/mass/powertrain/audio updates, and a separate experimental e-tron visual pass. Files and rollback backups were hash verified. The clean B-drive copy was not modified. This is a local development installation, not a new downloadable release.

## Latest repair and retest

The user confirmed that the e-tron loads after the motor-identity repair and that its thumbnail works. Future EV adaptation preserves motor/component IDs. Glass, stopped/moving wheels and cockpit steering remain unresolved; GR lights/exhaust and Porsche exhaust are still incomplete. All three factory palettes, corrected showroom statistics/class mapping, and the e-tron source thumbnail are installed. See [repair details and limits](FACTORY_PAINTS_AND_RECOVERY.md). All 122 automated tests pass; this does not prove crash-free gameplay.

## 20 October reference investigation

The requested importer/wheel-tools comparison is complete as an offline investigation. No additional live files or binaries were changed. Native controls and staged shader/layout trials are documented in [the existing-tools review](EXISTING_TOOLS_REVIEW.md). No garage-capacity patch is enabled.

## Wheel-shop packaging repair — 20 October

User retest: Audi moving stock wheels remain absent after repurchase and glass remains incorrect. Porsche wheels pass; its lights and animations remain missing. The archive-path repair did not resolve the stock rendering issue.

A separate offline Audi LOD diagnostic reuses six retained LOD3 draws for the missing LOD4/5 flags. All 33 mesh audit records retain their bounds, index counts, material and bone bindings; only those six LOD flags differ. This is a staged hypothesis test, not an installed fix or motion-shader conversion. No Porsche assets are changed by this diagnostic.

The converter now packages wheel AO textures under `Textures/AO`, matching the MIT importer reference. Two small asset-only repairs were installed in the C-drive development copy for Audi and Porsche, with guarded backups. Archive entry payloads are byte-identical; only AO entry paths changed. Yaris already uses the correct paths. No database, scene, geometry or texture encoding changed. This does not fix or validate the separate stock-wheel rendering path. All 124 automated tests pass. Glass, stock-wheel visibility, lights and animation remain unresolved. The unlicensed CLI source is not included in this patch.

## Latest upgrade pass

The four own entries now have supported source upgrade calibrations: 190 existing mechanical choices and 18 tyre choices. Existing IDs and unsupported tiers are retained. The Porsche now has its source 2023 thumbnail and a dark rough-plastic wing-trim approximation. Seven changed payload files and their available backups were hash verified. No new lighting or rear-steering behavior was enabled in this pass.

Test stock first, then individual supported upgrade choices and stock restoration. See [upgrade scope and thumbnail mapping](UPGRADES.md).

## First test pass

Use stock engine, transmission, clutch and weight stages first. Existing native upgrade tiers remain approximations. The Porsche uses a separate new entry. GR GT remains its existing entry.

1. Porsche: body/cabin rendering, wheel fit, seven gears and reverse, acceleration, stock steering and handling. Native running gear/animation/material carryovers remain.
2. E-tron: two gears and reverse; manual/automatic shifts after source clutch timing import. Inspect glass at oblique angles, lightbar, front lamps, brake/reverse/indicators, and wheel appearance. The static-wheel experiment removes unsupported blur proxies; wheels may look too sharp in motion.
3. GR GT: eight stock gears, V8 twin-turbo performance and native Audi V8 audio approximation. Verify stock weight/handling; no source rear steering is requested by its stock profile.
4. Check bank routing audibly. Offline bank availability does not prove the sound is appropriate.

## Still unresolved

- Projected front beams and independent one-to-one lighting controls. Current experimental mappings are not a universal solution. Preserve the user-confirmed brake/reverse/indicator behavior when refining other channels.
- Steering-wheel animation and animated skinning. Newly staged static wheel/exhaust previews are not installed in this pass.
- Selectable spacers: deferred; source tiers are reported but not installed.
- Rear steering: source profiles recorded, native FH2 backend support unconfirmed. No physics/visual emulation applied.
- Native upgraded weight/engine tiers, suspension articulation/contact behavior and complete aero/differential fidelity.

## Undo

Installations have separate receipts. Undo the newest Porsche and GR palette assets, then the e-tron/database recovery, then the earlier upgrade/thumbnail receipt, then the earlier Porsche/database package, then the e-tron asset package. Later file changes block restoration; do not bypass that guard. Saves were not edited and the game was not automatically launched.

See [stock adaptation details](AUTOMATIC_STOCK_TEST.md), [mass mapping](PHYSICS_MASS.md), and [static skinning research](SKIN_BINDPOSE.md). The desktop preview remains an older build; source/CLI development changes do not automatically update the released EXE.
