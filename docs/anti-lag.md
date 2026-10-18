# Anti-lag implementation candidates

## Evidence
Correct Yaris source stock engine3759 has Race single turbo3759003: on-throttle MomentInertia75, OffThrottleMomentInertia-1. Source anti-lag3759004 has on-throttle75, off-throttle300. The source field semantics/formula still need validation: do not assume300 is a direct RPM or torque target. Native selected turbo loader0x10648c0..0x1064d7e, called0x105d521, stores native inertia at definition+4 and has no off-throttle field. Native definition construction alone cannot implement dynamic anti-lag. FH2 native matched audio remains default; source audio conversion is deferred.

## Recommended staged route
1. Observe the selected turbo, throttle, RPM, boost/spool state and timestep in the native turbo update path. Establish units, owner lifetime, reset path and whether existing audio exposes boost and exhaust events. Keep diagnostics bounded and local. Find the boost state update rather than globally overriding definition inertia.
2. Implement a per-engine/per-selected-part control that changes off-throttle spool decay while retaining source ordinary Race on-throttle behavior. Preserve native pressure/boost and torque limits. Reset on removing the part, engine swap, vehicle reload and AI ownership changes. Source300 needs its formula understood before being used. Validate lift-off boost retention and reapplication response with identical gearing/conditions, independently of sound.
3. Reuse native exhaust/backfire event generation where available. Gate by selected anti-lag part, warmed/loaded engine conditions and lift-off state, with bounded cadence; avoid continuous per-frame samples. Align visible exhaust events with each actual sound event. This is an event adapter, not an always-playing audio loop.
4. Use installed FH2-compatible event sounds initially, with an explicit approximation note. Intake/turbo/exhaust variants and exact source modular audio stay separate. Do not claim source sound fidelity or implement boost by raising permanent engine torque.
5. Only after mechanics and resets work, expose separate Race Turbo with Anti-Lag menu selection and converter allocation records. Emit car/engine/part mapping plus version-gated runtime support. Unsupported executable versions must refuse the adapter cleanly.

## Alternatives
A native behavior/event extension is the preferred path: retains game-owned physics/audio scheduling but requires locating update and event APIs. A separate custom spool simulation would require validated torque coupling, timestep and lifecycle management, so reserve it for failure of the native path. Cosmetic pops alone could be offered as an explicitly cosmetic feature later, but do not expose them as functioning anti-lag.

## Acceptance tests
A/B regular Race versus anti-lag on same engine: boost decay on lift, boost recovery on reapply, unchanged steady-state maximum boost/power, correct effects/sound cadence, part removal resets, non-turbo engines unaffected, other cars unaffected, repeat with AI and load/save cycles. No save schema edits are needed for allocated native part IDs. No anti-lag modification installed at this stage.
