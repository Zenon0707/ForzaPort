# Physical turbo retention: native integration located

No live game or save files changed. This pass establishes a physical path, not an installed anti-lag implementation.

## Verified definition-to-physics chain
Native engine loader0x105ccf0 receives vehicle definitionRCX and forms engine-definition base+0x534. Selected turbo loader0x10648c0 receives turbo-output at engine+0x470, hence vehicle+0x9a4, through call0x105d521. It selects among three row references, checking their virtual validity and retaining the last valid row, then reads its MomentInertia. References may be consumed by the original call; any wrapper must inspect before invoking original and preserve all four arguments.

Physical initialization0x12e0a50 takes output physics objectRCX and vehicle definitionRDX (not outputR8: the function copiesRCX intoR8 internally). It reads turbo-presence from source+0x9a4 and inertia+0x9a8, scales inertia by float0.01 atRVA0x1dfc280, and writes presence at physics+0xdc4 and inertia at+0xdc8. Nonpositive active inertia is clamped to0.1. Both direct callsites0x12e112f/0x12e1141 belong to0x12e10e0; both need lifecycle coverage.

Physical update0x12f39d0 is directly called at0x12d3568 in0x12d3520 with same objectRCX and a float step argumentXMM1. It exits for no turbo. It reads candidate effective throttle+0x1530 and uses thresholds0.05 and0.01 to toggle flag+0x514, also considering flags+0x550/+0x554. That flag selects zero turbo target. In normal mode target derives from+0x534, bounded by constants7456.9985 and74.56998. Do not infer physical RPM units until calibrated.

Core integration, from instructions0x12f3b1a..0x12f3b3e:
- current state physics+0x508
- derivative+0x50c = (selected target - state) / physics+0xdc8
- next state = state + derivative * step
Native code then clamps the state and computes the boost multiplier+0x510 using existing map parameters and smoothing constant15. This is a physical state update, unlike the previously found audio function wrapper. Native state/multiplier clamps must be retained.

Yaris Race inertia75 becomes0.75; source anti-lag off-throttle300 would become3.0 if translated through this same scaling. In the located denominator formula that gives one-quarter the instantaneous decay rate. Normalized offline calculation confirms direction only: after0.2seconds towards zero, starting1, results~0.765ordinary/~0.935retained. This is not a gameplay simulation or proof FH6 uses an identical integration formula.

## Narrow test-build design
Record selected source/allocated part identity against vehicle-definition address while native turbo rows are valid. On BOTH physical initialization paths, clear/update a bounded per-object mapping from that definition record. Do not recognize cars by float fingerprints or assume a pointer remains owned forever. Enable only the explicitly allocated anti-lag part; Race/stock/unknown/default selections write disabled records. Removal, rebuild and memory reuse must reset it.

For the first Yaris stock-engine prototype, use source300/75 retention ratio only when mapped part is selected, native off-throttle flag+0x514 is active, and state is positive/finite. Preserve original denominator for spool-up and all other vehicles. Prefer selecting a temporary local denominator in the exact integration path; a wrapper that temporarily overwrites object+0xdc8 must first establish single-owner physics update execution and restore it on every normal path. Avoid global definitions/shared inertia edits. Native target/clamp/boost limits remain authoritative. This remains an experimental native adaptation, not a claimed FH6 port.

Four original call instructions plus three unused12-byte executable padding regions verified in candidate-hook-bytes.json. These are OFFLINE guards only; no DLL built or patched from them. The physics object/selected-part bridge, concurrency/lifetime and removal tests remain requirements before deployment. Sourcepart3759004 was previously removed/remapped to Race; allocating/exposing a real anti-lag choice also requires auditing that remap and native upgrade menu metadata, not merely reinserting a row.

## Next proof
A bounded diagnostic build should observe selected turbo identity, physics object registration, effective throttle, native off-throttle flag, step, state, derivative and boost output. Confirm expected transitions on lift/reapply and Race/stock part removal before enabling retention. Then A/B retained boost, unchanged on-throttle peak and proper reset. Native backfire/effects integration follows the mechanical test; no cosmetic-only implementation is labelled anti-lag.
