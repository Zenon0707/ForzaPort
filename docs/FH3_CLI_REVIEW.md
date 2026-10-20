# FH3 CLI source review — 20 October 2026

Reviewed `ForzaToolsCli_patched (1).zip` from the user's Downloads. SHA-256: `b37018fc28780d8464345c71150a9b6e964265f9dd4ac183ad3c28139ab27545`. Source texts were extracted separately with path checks; neither downloaded executable nor original build/patch scripts were run. Embedded AGENT_PROMPT.md is external reference content, not project instructions.

## What is implemented

The standalone material pass contains real binary parsing/writing, MTPR v3-to-v2 parameter serialization with trailer CRCs, material/shader path remapping, optional local texture bundling, swatchbin outer-container downgrade, modelbin MatI rewrites and ZIP/manifest checks. These are useful compared with simply replacing every material by a native approximation.

Shader selection is heuristic. Unavailable textures can be replaced with similar native textures or dropped; incompatible parameter types may also be discarded. This can satisfy dependency validation while changing appearance. Container downgrade does not itself swizzle or transcode texture content. Library/shader existence checks do not validate the full native vertex-input contract audited with the FM5 importer.

## Source versus release caveat

The release README states that geometry and swizzle stages are stubbed. The supplied source is more nuanced: Program.cs calls real ModelbinConversionService and CarbinConversionService implementations from external ForzaTechStudio-Main paths. Those projects/services are not contained in this ZIP, so it is not a complete standalone source build. Stubs.cs explicitly replaces texture detection/metadata, database lookups, custom ZIP enumeration/extraction and path-service scaffolding. The release EXE's behavior has not been verified by running it.

The full convert-car command also copies existing animation files rather than implementing FH6 animation/IK retargeting, accepts an optional external TexConv executable, copies Lights.bin as-is, and defers game database integration. Texture conversion failures warn and retain originals; they do not necessarily make the overall command fail. These policies must not be adopted as release-readiness checks for ForzaPort.

## Independently reproduced offline checks

A separate .NET8 harness compiled only the four inspected Fix*.cs files. Its own entry point permits selftest or read-only modelbin roundtrip, never the full original CLI or external process launch.

- Chrome and satin-chrome fixture conversions are byte-identical to the provided FH2 references.
- Four other fixture material pairs differ because roughness texture parameters are dropped with this fixture context. The supplied acceptance test only requires the two chrome pairs, despite broader claims elsewhere in the documentation.
- Supplied reference-car archive: 90/90 modelbins round-trip byte-identically.
- Current converted Audi archive: 207/207 modelbins round-trip byte-identically.

These verify specific parser/material behavior, not rendering, physics, lights, driver animation or a complete two-stage import. No game file, save or executable was changed. The full CLI was not run and no FH6-to-FH3-to-FH2 result is claimed.

## Decision for ForzaPort

Retain the material serialization, CRC and dependency-resolution findings as reference. Evaluate preservation of source paint/roughness/normal parameters before accepting generic shader or texture substitutions. Keep the native-shader input audit from the FM5 tools alongside it. Test a single wheel/glass material end-to-end before any full-car chain.

The source ZIP does not include the FH3 material/texture libraries or the referenced Studio service projects. A controlled chained comparison therefore still needs those actual inputs and verified service versions. It is not a drop-in replacement for ForzaPort's registration, upgrades, physics, audio or reversible installer.

No license file was supplied in the inspected archive, so its code and embedded test-car/material assets have not been redistributed in ForzaPort. Only these findings and compact test results are committed.
