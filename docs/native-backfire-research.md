# Native backfire and turbo investigation

No live game files changed in this pass. GitHub connector retry still returns repository-not-found; manual source upload remains available.

## Confirmed offline findings
- Native BackfireLevels table exists with ExhaustLevel/CamLevel/BackfireLevel. Function RVA0xf58e50 queries it and stores the selected level in the burble object+8. This is global upgrade-driven metadata, not per-part anti-lag.
- Native RTTI identifies BurbleBackfirePhysics, vtableRVA0x2e6b080. Constructor at0xf514a0 embeds it at owning object+0x4e20. The vtable has only a deleting destructor; do not mistake this for a virtual physics update entry.
- Vehicle routine0xf7b310 calls0xf7dd70 at0xf7b4d6 and0xf7d8a0 at0xf7b50a, passing that embedded object, float argument xmm1 and a referenced vehicle interface. These are concrete burble/backfire update candidates; the float appears timestep-like but must be established before hooking.
- Function0xf7d8a0 gates on level+8, clears event state+0xc, reads level-indexed constants atRVA0x1ff4e20/30/40 and vehicle virtual methods. Those virtual slots need semantic identification before any conditions are changed.
- OnBackfire serialization references at0x1070f01/0x1073b27; native FMOD parameter setup for Backfire at0x100c180 and TurboRPM at0x100c740. Binding names alone do not establish a safe event invocation API.
- BackfireMinRandTime/BackfireMaxRandTime deserialization at0x130b390 writes two floats at output+0/+4. These are serialized settings, not proven per-car knobs. Avoid global timing edits.
- TurboBoostRateOfChangeFunction RTTI vtable0x2e72e40 leads to0x1000ba0/0x1008720, appearing to be an audio/parameter function wrapper. This is NOT proven to be the physical turbo spool integrator.
- Native turbo0x12bcc20 is only a leaf zero-initializer for0x2c bytes; it has no pdata record. The initial attempt to locate it via unwind records failed because leaf functions may omit them. Exact bounded disassembly confirms zeroing, not a turbo-update hook.

## Next mechanical proof
Locate actual live spool state and its per-timestep writer, then trace boost/throttle/RPM units and engine ownership to the selected native turbo part. Source OffThrottleMomentInertia300 must be understood in its formula; do not treat it as boost target, RPM or direct torque. Apply only to allocated anti-lag part, reset on removal/engine swap/load. Retain ordinary Race on-throttle limits. After mechanics, feed bounded native burble/backfire events into existing presentation/audio. No custom audio loop or constant torque bonus.

## Reproducibility and limits
Local exact disassembly and string/RTTI/xref inventories are retained in this research folder. RVA names refer only to the locally guarded executable SHA2563ec04c6163fb5614e3d351ba0570d39b846041a257715d6340eceb03ccb7f0a3. Candidate offsets/string hits are search evidence, not patch authorization or demonstrated runtime semantics. No anti-lag build is ready to install.
