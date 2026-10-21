# RC1 fresh Porsche runtime regression — 21 October 2026

**Release gate: unresolved.** Registration/install success and parser success do not establish rendering compatibility. No conversion correction or new EXE is claimed by this investigation. Do not distribute this build as gameplay verified.

## Preserved evidence

- Failed build: `C:\Users\Sham\Documents\Codex\ForzaPort Builds\POR_911GT3RS_23-20261021-184136-748828`.
- Actual test bundle: `C:\Users\Sham\Downloads\ForzaPort-RC1-Complete-Test`. Its EXE and ModelProbe match the canonical RC1 hashes recorded in LOCAL_DEVELOPMENT_MAP; version skew was not found.
- B-drive import was undone by the user. Empty registry/missing installed ZIP is therefore expected, not proof of installer failure.
- Read-only reference: development installation's `mediapc/cars/zz_gt3rs_23`. Earlier exterior success is user evidence for that installation, not a clean-build acceptance result.
- Compact local audits: workspace `outputs/day79-geometry`. Source archives, failed package, installed cars and rollback files were not modified.

## Confirmed findings

1. Failed source-shell body and earlier working source-shell body are byte-identical: SHA-256 `6a29702173bc8d156f7f1f0e7066056a88d649c784bb7ecbe5b7494107dfb1b7`. Both contain 38 draws, with indexed position bounds matching the original source. This excludes a different converted body payload between these two outputs; it does not prove the renderer selects it.
2. Both carbins bind that body in fixed CarBody, Version 15, identity transform/root, draw mask 5 and LOD mask 127. Their generated body metadata also shares default/zero GUID and assembly fields. These defaults are a compatibility hypothesis, not an established regression cause.
3. Both outputs retain a separate 62-draw native-path donor body. Although its file hashes differ, audited index counts, per-draw bounds, LOD flags, rigid bone indices and skinning counts are identical. The older native-path file is not evidence of a source body replacement.
4. Failed wheel aliases, including the donor-named LR resource actually referenced by all four WheelStyle entries, have identical converted hashes (`2b0146481ec83a65…`). The newly named LF file is therefore not the only converted resource. Missing alias propagation is not established.
5. Failed wheel has 56 draws; earlier working reference has 53. Source/failed indexed rest-position bounds match; no uniform static scale discrepancy has been demonstrated. Physics tyre radius must not be used to invent a geometry multiplier.
6. Failed wheel retains morph buffers v1.1; the older working reference uses v1.0. Upstream BufferHeader reads/writes the same header layout for both minor versions. A version-byte change alone is not a justified correction. Position decoding changes base positions to float3 and resets position scale/translation while retaining morph payloads; runtime morph semantics remain a hypothesis requiring evaluation.

## Implementation traced

| Module/function | Relevant behaviour |
|---|---|
| `ModelProbe/NativeSceneClone.cs`, `StageShell` | Copies verified converted models into source_shell, removes native exterior/interior references, adds source models to native CarBody; donor files remain separate on disk |
| Same, `Build` / `RebaseAssets` | Scene identity/reference rebinding and material resource rebasing |
| `ModelProbe/CockpitLod.cs`, `Stage` | Adds cockpit variants; does not replace the exterior platform body |
| `ModelProbe/SourceVisualGraph.cs`, `Stage` | Source upgrade graph integration; conditional selection still needs runtime evidence |
| `app/source_wheels.py`, `stage` / `audit` | Converts and copies every discovered wheel alias; validates alias provenance/hashes |
| `ModelProbe/StockWheelPreview.cs`, `ConvertSource` | Material approximation, normal/position conversion, rigid skeleton mapping; preserves source morph buffers |
| `ModelProbe/PositionRepair.cs`, `Apply` | Packed base positions become float3; not a morph-delta conversion |
| `ModelProbe/GeometryEquivalence.cs`, `Run` | Indexed rest-pose geometry validation, not draw selection, animation or runtime rendering validation |

## Missing evidence and next test

**The one decisive missing body observation is the actual model resource selected/opened by FH2 for this car at runtime.** Static references and file hashes cannot establish that. The existing scene-render audit also excludes shared models, so it is not a complete conditional draw-graph audit.

Next, prepare an isolated diagnostic package/target, with complete fixed/upgrade/shared resource inventory and distinguishable source/donor resource provenance. Capture game file access/resource-resolution evidence during the user's test (including archive entry resolution if paths alone identify only the car ZIP). Establish whether the source-shell body is loaded before altering scene metadata or model buffers. No live installation or diagnostic substitution is authorised by this report.

Then test wheel rest and morph behaviour separately using the selected resource and native deformation parameters. Preserve tyre dimensions and source geometry; do not introduce a car-specific scale constant or disable validation.

## Validation boundary

Existing helper audits completed for source, failed and older body/wheel resources. Targeted comparisons confirmed matching body bytes, binding masks, old native-path geometry metadata and all failed wheel alias hashes. No new implementation was made, so no converter regression suite was rerun. No new EXE was built and no game launched. Packaging a corrected candidate remains blocked on an evidence-supported generic correction and subsequent user runtime acceptance.
