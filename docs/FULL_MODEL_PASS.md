# Broad model and cabin test

The initial e-tron display label was manually supplied as a developer test label, including a duplicated year/make. Its existing EN/GB string is now `RS e-tron GT`, preserving string IDs and all unrelated strings. Source localized-name resolution is still future work; this cleanup is not an automatic FH6 name import.

The first shell retained its Model S cabin. Scene inspection confirmed native interior LOD and pillar/mirror references. Both cars now use converted source rigid cabins, removing those donor interior references. Whether this removes every visible roof artifact needs player confirmation; this is a model assembly issue, separate from the electric motor adapter.

## Conversion inventory

- e-tron: 114 model files in source ZIP; 112 render-model candidates attempted; 111 geometry-verified. Source steering wheel rejected because it is skinned.
- GR GT: 85 model files; 83 candidates attempted; 82 geometry-verified. Source exhaust rejected because it is skinned.
- Skeleton and proxy aggregate files are not treated as independent rigid render parts.
- Stock branch selection remains deliberate: successfully converting an upgrade variant does not mean installing every mutually exclusive bumper or body kit at once.

Source LF wheel models were reattached to native wheel skeletons, using native blur material approximations; their indexed geometry matched source with zero position error. All 24 caliper/rotor/control-arm models passed native bone-name/bind-matrix checks and source geometry verification. Verified visible parts replace corresponding own-car native assets. Source suspension geometry is not synonymous with a full suspension physics port: native placement, articulation rig, wheelbase/contact behavior and tire dimensions remain in this test.

Two wheel helper bugs surfaced: underscore/non-underscore LF filenames, and multiple native blur recipes. Both aliases are accepted. The lowest material-ID native blur recipe is an explicit approximation, not an exact source blur conversion.

## Installed C: test

- e-tron: 83 changed/new asset files, including its rebuilt car archive and wheel archive.
- GR GT: 17 changed/new asset files.
- Audi label: two locale archives; only the owned existing car string changed.
- Database and working motor/gears remain unchanged. No new roster entries or saves are written. Separate reversible receipts cover each update; undo newest first.

Audi steering-wheel caveat: the Model S wheel is bundled in its dashboard, with no standalone scene model to retain. It is absent in this test rather than retaining the entire donor dashboard. GR GT steering wheel is converted but static. Source cabin screens, gauge behavior, steering/wiper animation, glass, texture fidelity and alignment still need work. Geometry checks do not establish their appearance in game.

Test roof/headliner clearance, seats and dashboard placement, cockpit view, wheel spin/steering, brake/control-arm fit and low-speed suspension movement. Repeat close and distant external views. Report clipping or stationary/misaligned moving parts. Keep stock drivetrain/transmission for the electric test.

The generic existing-car update pipeline supports source cabins; moving-asset replacement was explicitly assembled and verified for these two tests and is not yet a universal automatic suspension adapter. Label updates have a narrow installer mode allowing only owned EN/GB strings, without a database rewrite.
