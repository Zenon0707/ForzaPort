# 0.10.15 instrument evaluation

Generic analogue needle adapter detects intrinsic gauge bones, requires a corresponding native controller/track, rigid source meshes and aligned axes. It splits animated needle draws from static geometry, rebases to native bones and compensates pivots in the scene. Native controller clips and binds remain unchanged. Rest geometry, indexed buffers and serialized metadata are checked; native dial ranges remain approximations.

Digital fallback detects the exact source digital-screen shader role and requires a valid donor digital material and XAML. It replaces material bindings using the native donor display, preserving source geometry/UVs. It does not reproduce source XAML design, fonts, artwork or all units. Unsupported cases remain explicit.

Dark/light history table colours are explicit. 29 focused Python tests passed; C# analogue mesh/pivot/axis and digital role/layout tests pass. Additional GUI, UV and AO regressions are recorded locally. No source-car conversion, game launch or installed-car modification performed by the agent.

Source rear-steering suspension settings have no equivalent native table/link; visual rear-wheel steering is also unimplemented. Source spacers remain reported but not selectable. The linked external wheels mod requires both database changes and its own runtime; no integration or source copying is included.

Use the matching EXE/helper and retain the supplied dependency notices and credits. Source game resources are user-supplied. Real conversion and gameplay tests are user-operated.

## RC acceptance

0.10.16 is the intended release-candidate milestone, with four-wheel steering as its primary development target. This 0.10.15 checkpoint does not implement rear steering. A verified connection to native rear-wheel orientation and tyre-force calculation is still required; extracting source curves alone does not meet that requirement.

Drift suspension is partial: compatible existing native choices are calibrated, but missing source drift choices and source-specific drift steering behaviour are not automatically supplied. The historical custom drift hook is excluded from the official runtime.
