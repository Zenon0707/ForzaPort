> Historical checkpoint: use [TEST_NOW](TEST_NOW.md) for the currently installed pass and [STATUS](STATUS.md) for later corrections. Do not replay this page as the current build sequence.

# Current development tests

On 19 October 2026, the development C-drive test installation received the 2023 Porsche 911 GT3 RS import, e-tron/GR GT stock geometry/mass/powertrain/audio updates, and a separate experimental e-tron visual pass. Files and rollback backups were hash verified. The clean B-drive copy was not modified. This is a local development installation, not a new downloadable release.

## Latest repair and retest

Current checkpoint: [matte wheel finishes and revised GR GT rear regions](MATTE_WHEELS_AND_REAR_REGIONS.md) are installed (14 files), with front lamps preserved after user confirmation. No geometry changed. The previous satin finish failed gameplay feedback. Separate [FH5 Sesto model/scene trial](FH5_MODEL_TRIAL.md) is staged only, with unreadable database output; no FH5 car installed. [Concise status](STATUS.md).

Newest pass: user confirms GR GT wheel motion and DRLs, but reports Audi green inserts, GR GT bad rim finish/no brakes/no forced main lamps and Audi lightbar speed glitches. Seventeen payload files now carry a neutral native satin rim finish (morphs/blur retained), separate GR GT projector17 versus DRL15, explicit brake0 and an Audi red bar emitter at all LODs. Offline checks and rollback hashes pass; runtime result is pending. See [neutral finish and lamp-role tests](FLAT_WHEELS_AND_LAMP_ROLES.md).

Latest user feedback: GR GT reverse lights work, front lamps still fail; Audi morph-removal test produced tiny rims, and both wheel finishes remain wrong. The rejected Audi diagnostic is rolled back. A fresh 13-file test now restores complete source wheel draws/morphs with native blur and source-colour painted-metal finishes on Audi/GR GT, plus transparent GR GT headlamp lenses. Installed files/backups, archive equality, source geometry and visible shader contracts pass offline checks. No game launched; runtime outcome pending. See [scope and tests](COMPLETE_WHEEL_LENS_RECOVERY.md). Porsche is unchanged.

At user authorization, the staged lighting feedback patches are now installed (10 payload files), followed by a separate six-file Audi static-wheel morph diagnostic. Stock wheel draws no longer use morph buffers; named controller channels and base geometry are preserved. Test stock wheels stopped/moving before wheel-width/profile upgrades. The donor-channel finding is retained and generic 15-to-17 guessing is disabled. See [wheel diagnostic](WHEEL_MOTION_DIAGNOSTIC.md) and [honest converter readiness](CONVERTER_READINESS.md). No game was launched.

Latest feedback confirms loading, GR GT exhaust, Audi glass/front lamps and GR GT/Porsche rear lamp improvements. Reverse remains missing on all three, indicators remain incomplete, GR GT front lamps fail and Audi lightbar surface is pale. Seven-model follow-up is staged only, with native shader/header checks and preservation of working materials. See [lighting feedback and limitations](LAMP_FEEDBACK.md). No additional live installation occurred in this pass.

User confirmed corrected Porsche exhaust loads and renders. At their request, the remaining fixes are installed together in fresh packages: corrected GR GT exhaust, Audi role-specific glass/front emission/wheel LOD fallback, and partial GR GT/Porsche emission. The working Porsche exhaust is preserved. All 38 installed payload and backup hashes pass; database and unaffected dependencies are preserved. This combined pass awaits gameplay testing. Animation and projected beams remain unresolved.

The two-exhaust retry also hung during loading. Both were rolled back. Investigation found a shared malformed header: skin buffers were removed without reducing Modl.BuffersCount (GR GT 7 declared/5 actual; Porsche 8/6). The converter now updates that count, and C#/Python validation rejects stale mesh/buffer/layout/material counts, including archived modelbins. All 133 tests pass. Corrected binaries differ from the failed ones by exactly one byte each. Only the corrected Porsche exhaust is installed for the next isolated loading test; GR GT is rebuilt/staged. Runtime resolution remains unconfirmed. See [exhaust repair](EXHAUST_BUFFER_RECOVERY.md).

User confirmed normal loading after rollback. At their request, only the GR GT and Porsche fixed exhaust attachments have been reintroduced as a two-change test. Six payload files and backups are verified. Glass/lamp and Audi wheel experiments remain rolled back. Loading and exhaust visibility for this retest are pending.

Latest status: the user reported extended loading/RAM plateau after the experimental visual passes. All six glass/lamp and wheel/exhaust receipts were rolled back to the last user-tested baseline. Forty restored/removed paths were hash-checked. Experimental packages are marked runtime-rejected and the installer refuses them. Normal loading after recovery still needs user confirmation; no game was launched. The offline shader checks did not establish runtime compatibility. See [scope, evidence and rollback](VISUAL_RECOVERY.md).

The user confirmed that the e-tron loads after the motor-identity repair and that its thumbnail works. Future EV adaptation preserves motor/component IDs. Glass, stopped/moving wheels and cockpit steering remain unresolved; GR lights/exhaust and Porsche exhaust are still incomplete. All three factory palettes, corrected showroom statistics/class mapping, and the e-tron source thumbnail are installed. See [repair details and limits](FACTORY_PAINTS_AND_RECOVERY.md). All 122 automated tests pass; this does not prove crash-free gameplay.

## 20 October reference investigation

The requested importer/wheel-tools comparison is complete as an offline investigation. No additional live files or binaries were changed. Native controls and staged shader/layout trials are documented in [the existing-tools review](EXISTING_TOOLS_REVIEW.md). No garage-capacity patch is enabled.

## Wheel-shop packaging repair — 20 October

### Installed offline-validated follow-up

With user authorization, the Audi LOD diagnostic and fixed source exhaust models for GR GT and Porsche were installed in the C-drive test copy. No game was launched. Twelve payload files passed installation hash checks and have guarded rollback receipts. All 124 regression tests and the bounded skin-decoding self-test pass.

- Audi: four car-owned wheel aliases and the car/library archives now carry the LOD4/5 fallback. The six changed draw flags reuse existing LOD3 meshes. This remains a rendering hypothesis, not a proven moving-wheel repair.
- GR GT: added the source exhaust as a fixed rest-pose attachment. All 82 prior scene bindings are preserved; 37,542 indexed corners match source positions with zero measured error.
- Porsche: added its source exhaust as a fixed rest-pose attachment. All 85 prior scene bindings are preserved; 17,988 indexed corners match source positions with zero measured error.

Neither exhaust has animated flex. The changes preserve database, physics, palettes and existing lighting. Glass was inspected but not patched: Audi exterior and interior panes still use the generic `gls_clear` approximation. A role-specific native window contract remains to be validated. Porsche lights and animation remain incomplete. User tests should cover moving Audi wheels and exhaust visibility on GR GT/Porsche; in-game fit and material appearance remain unverified.

User retest: Audi moving stock wheels remain absent after repurchase and glass remains incorrect. Porsche wheels pass; its lights and animations remain missing. The archive-path repair did not resolve the stock rendering issue.

A separate Audi LOD diagnostic reuses six retained LOD3 draws for the missing LOD4/5 flags. All 33 mesh audit records retain their bounds, index counts, material and bone bindings; only those six LOD flags differ. It was subsequently installed as the follow-up above; it remains a hypothesis test, not a motion-shader conversion. The wheel diagnostic does not change Porsche wheels.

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
