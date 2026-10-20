# Matte wheel test and GR GT rear regions

User confirmed GR GT front lamps now work. The satin-rim trial still looks wrong on Audi and GR GT. GR GT's main rear running region responds, but the intended brake regions are at the sides. The user deferred indicators and reported a flashing GR GT lightbar at speed.

The latest installed pass uses the native Porsche wheel's `paint_matteblack` instance, rather than reflective machined satin. All decorative rim material slots share this matte instance; blur and cavity materials remain unchanged. Every nonmaterial wheel blob is byte-identical to the preceding live wheel: positions, indices, normals, layouts, meshes, morphs, controller names, skeleton, LODs and counts are preserved. This is a finish-only test; it cannot establish that the remaining symptom is only a material issue. Source insert colours, carbon detail and badges are intentionally omitted.

`--wheel-flat-finish` now requires the verified texture-free matte-black instance; the rejected satin template fails before output creation. The earlier source-colour recipe remains disabled. No geometry merging or morph removal is used.

GR GT side slot 4 and centre slot 3 return to native red running channel 32. The smaller side slot 3 becomes red brake channel 0, following the user's region feedback. This replaces its temporary amber indicator approximation; exact brake/indicator mask overlap is deferred. Working front DRLs/projectors, reverse and all Audi lamps are untouched. Whether running32 removes the reported flicker still requires a test.

Fourteen payload files are installed with verified rollback backups (Audi six, GR GT eight). All untouched dependencies, front lamp models, database identity and archive equality verify. Five changed model types have complete visible native shader inputs. No game was opened. Test matte wheel surfaces at rest/moving and GR GT running bar/side brake regions. If wheel artifacts remain, investigate blur/proxy rendering and texture bindings rather than claiming another material-only repair.
