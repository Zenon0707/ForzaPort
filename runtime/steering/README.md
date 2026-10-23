# Opt-in generic steering runtime

GPL-3.0-or-later, matching the Extra Options base. Current official source commit: 26225c079b65b5307f0acc46f5ffdce2a6d8e097. The historical Azimuth release tag still points to a header identifying 0.2.88; the overlay builder deliberately uses the pinned current 0.2.98 source instead. It does not rebuild the historical ForzaPort fork.

Build with scripts/build_steering_runtime.py using the pinned official source archive and Zig 0.15.2. The script verifies the archive SHA, applies exact checked integration edits and ships the complete modified corresponding source. It generates app/experimental_runtime.json for exact runtime verification. Official source archive: https://api.github.com/repos/RokkuDayo/ForzaHorizon2_ExtraOptions/zipball/26225c079b65b5307f0acc46f5ffdce2a6d8e097

Seven version-guarded patches reuse the earlier suspension loader, physics constructor and update call sites. The wrapper writes only the two established front steering-limit fields: definition +0x5c, physics +0x385c. It does not transfer response rates, tuning scales or rear-steer values. Startup patch signatures use the upstream engine's validation/rollback mechanism.

Each receipt-owned mediapc/cars/<media>.fpsteering file contains FPSTEER1, uint32 count and up to 64 little-endian int32 car/part IDs plus float32 maximum/filtered degrees. Startup reads at most 4096 records, rejects malformed/duplicate records, skips reparse points and disables ambiguous cross-file selections. Unknown selections leave native steering untouched. Complete mappings include source-stock restoration for otherwise unmatched native choices, reported as an approximation.

A source Drift profile is recognized by semantic profile name, not profile number, archive or vehicle name. An extra native Race-labelled suspension is intentional. Existing native part identities and shared resources are preserved; cloned physics dependencies get new IDs. Recipient rebasing updates every runtime map ID and reseals the archive/sidecar.

Native policy test: zig cc -I runtime/steering tests/native_steering_policy.c -o steering-policy-test.exe, then run it. Python coverage is tests/test_experimental_steering.py plus runtime and incremental-import tests.

No runtime gameplay verification is claimed. Physics object lifetime, constructor/update coverage (especially EVs), menu differentiation, turn-circle behaviour and tuned steering interaction remain acceptance risks. The 64-slot live-object cache is bounded. Four-wheel steering has no supported force/visual hook and remains unimplemented.
