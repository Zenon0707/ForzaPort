# Existing tools review — 20 October 2026

Investigation requested before continuing the Audi visual fixes. No live game, save, launcher, loader DLL or game binary was modified. All 45 payload hashes from the latest installed repairs still match. The previous permission to install was superseded by the request to stage and validate first.

## References and provenance

- [FM5 importer v1.0.2](https://github.com/conner-mcvay/fh2-mods/releases/tag/fm5-importer-v1.0.2), commit `5c3363e0d0b90257a37d97c98f3bfea6b2f4bbd1`.
- [FH2 Wheel Tools v1.0.0](https://github.com/conner-mcvay/fh2-mods/releases/tag/fh2-wheels-v1.0.0), commit `cf1284fd85edf52f127fd6f93ab8a0f8041c8d55`.
- Current Extra Options source inspected at `0080d345a129a442e57da7d75d95dce2dc24439d`, plus the locally installed custom build's available source.
- [Shared FH2Patch folder](https://drive.google.com/drive/folders/14QPFhHurp6pydryWuFDa6fKKMobmsC0F): README, plugin development guide and folder inventories inspected through Google Drive. It contains CarCount, an injector, sample plugin, no-dirt and AI-hide resources. CarCount is described as a database inventory, not a capacity patch. No verified 550-limit patch was identified there. Binary plugins/injector were not executed or installed; this is not a binary audit of them.

The two MIT model-converter source files are pinned unchanged under [research/fm5-reference](../research/fm5-reference/README.md), with upstream license, hashes and a separate audit wrapper. No game assets are redistributed.

## What can be reused

| Area | Existing implementation | ForzaPort decision |
|---|---|---|
| Materials/layouts | Fm5ModelConverter resolves native material shaders, reads DXBC input signatures, rebuilds UV/tangent layouts and verifies structure. It adds a native glass override for empty FM5 window parameter blocks and redirects unsupported car-local shaders to library counterparts. | Reuse as a staged contract audit after FH6-to-native wire conversion. Do not assume material replacement alone gives a compatible layout. |
| Wheels | WheelSwap separates car-owned stock assets from wheel-shop archives. Shop archives use `<name>_wheelLF.modelbin` and `Textures/AO/<name>_wheelLF_AO.swatchbin`; wheel shop entries need a non-stock List_Wheels row and WheelAnnotations. | Validate both routes independently. Preserve stock IDs; a future optional shop wheel should get its own identity. |
| Rear rims/spacers | Wheel Tools supplies existing runtime hooks and menus rather than relying on absent stock database features. Rear rims require an aftermarket front rim. | Investigate integration instead of inventing another hook. Its slot/save-column reuse and loader chain must be checked against our custom runtime first. It borrows the save TireBrand field. |
| Lights | Add-CarLights matches lamp roles, rebinds donor mesh paths/bones, fits projection placement to target geometry and retains light-record order. | Reuse parsing, bone validation and placement methodology. It is donor lighting, not proof of independent FH6 lamp-state translation. Preserve confirmed Audi channels. |
| Registration/upgrades | Export-Fm5Car traverses source owner/dependency tables, retains native-only data, reports conflicts and stages layered installation. | Reuse dependency/conflict validation ideas. FH6 schema/IDs are different; importing its SQL unchanged would be unsafe. |
| Audio | Explicit native sound donors. | Compatible with current approximation policy; no need to port incompatible FM5/FH6 sound banks blindly. |
| Undo/media | Layered file backups, stale-file rejection and mediapc overrides. | Continue current guarded installer. The importer also documents native zip/zipmanifest requirements; audit any archive-only packaging separately. |
| Animation | FM5 archive assets start much closer to FH2's native scene/skeleton/clip formats. | This does not solve FH6 skinned meshes, source driver IK or clip retargeting. Existing static exhaust previews remain staged, not animated support. |

Wheel Tools installs through an azimuth-tls DLL forwarding chain. FH2Patch uses a different injected host. Neither was added to the current installation. Existing loader ownership/hash checks must be respected rather than stacking these blindly.

## Audi results

The reference audit ran against our current car archive and a native Tesla control:

| Audit | Models | Candidate layout changes | Missing visible-colour semantics | Shadow-only warnings |
|---|---:|---:|---:|---:|
| Native Tesla | 28 | 0 | 0 | 0 |
| Current Audi | 47 | 19 | 0 | 20 |

Candidate outputs preserve index-buffer and position-stream bytes and pass the reference structural checker. Shader signatures are unions of variants; the 20 warnings concern position-only shadow draws, not visible glass/rim draws. These results do not establish a rendering fix. Every candidate remains offline.

All 33 retained wheel draws match FH6 source index counts and bounds; the original wheel contains 51 draws. Every draw references `<root>`, whose matrix is unchanged. Spindle/trunk transforms differ, but are unreferenced by these draws, so they are not evidence of a wheel-placement failure. Do not alter vertices or bind matrices on that basis.

The current wheel is declared IsStock=1. Stock rendering uses car-owned assets; addon archive success alone cannot establish stock-wheel success. The generated addon archive has AO files at its root, whereas the reference loader expects `Textures/AO`. That is a concrete packaging defect for the addon path, but not a sufficient diagnosis of stock-rim disappearance.

Omitting blur proxies removed all LOD4/5 wheel draws. The remaining draws cover LOD0–3 only. A speed/distance selection issue is a testable hypothesis; the selected runtime state has not been captured. Reuse an existing native motion strategy and validate every LOD instead of assuming normal static meshes cover every state.

A separately staged FH6 wheel-AO texture roundtripped through the native tiler, but its encoding differs from the native template. It is not approved for installation. Texture identity/encoding, UV transforms and material defaults remain separate from mesh geometry.

## FH2 or FM5 wheel target?

The importer explicitly converts FM5 models for FH2 shaders. There is no evidence in this implementation that the addon loader requires an FM5 target instead. FM5/FH2 wheels share legacy Mesh1.7, but shader contracts differ. Our converted Audi also has Mesh1.7/VLay1.1, while some buffer/morph blob minor versions differ from the native Tesla. That deserves validation, not an automatic target switch. The legacy reference parser cannot read raw FH6's newer bundle directly.

No successful third-party FM5 car/wheel binary was available in these references (the importer distributes no game assets). The comparison therefore covers its actual implementation, native controls and our current converted assets, not a claimed bit-for-bit comparison with an FM5 import captured in-game.

## Garage limit

The exact local FH2 1.0.0.64 executable has SHA-256 `3ec04c6163fb5614e3d351ba0570d39b846041a257715d6340eceb03ccb7f0a3` and timestamp `0x565501ed`.

Two relevant checks compare ownership count plus pending additions against 550: RVA `0x2cb6d1` (addition rejection) and `0x2e780c` (full predicate). The count helper at RVA `0x2e0210` executes `SELECT COUNT() FROM %s`. The ownership collection initializer at RVA `0x2f7740` builds its table name from the career prefix plus `Career_Garage`; the same object uses that count helper. The full predicate is called from multiple UI/acquisition paths. This supports a 550-owned-car limit, not a 550-row vehicle registration limit. Separate registration/runtime capacity is still unproven.

Two other immediate-550 occurrences are unrelated: a Granny assertion line number and an ExtraBlack enum value. Never replace all occurrences. The current installed database has 358 registered rows; native has 355 and the source database has 682. These counts do not prove that the entire merged roster can be registered or owned.

No capacity patch was found in either inspected Extra Options source tree or the reviewed importer/wheel code. That is not proof that every Azimuth/runtime build leaves these checks untouched; runtime ownership of the sites must still be verified.

[The research-only candidate](../research/garage-limit-candidate.json) records the exact image hash, both full instruction bytes and their different immediate offsets. No replacement limit has been selected, no executable has been generated, and nothing was applied. A releasable solution needs allocation/serializer inspection, isolated boundary tests at 549/550/551, purchase/gift/reward paths, save/reload and rollback. Prefer a byte-verified version-specific runtime extension over blindly editing azimuth.exe. Tuning/livery limits need separate consideration.

## Next visual pass

1. Add route-specific wheel/AO validation, reconcile LOD4/5/motion handling, and test the existing rim without changing geometry.
2. Use native shader-contract audits and proven glass parameter policies; investigate source AO/UV/finish separately. The current audit does not establish a visible semantic omission.
3. Translate source lamp roles and projection bindings using the reference parser/placement checks, preserving confirmed channels.
4. Stage explicit static exhaust fallbacks separately from animated conversion; retarget driver seat and steering pivots with readback validation.
5. Keep unsupported animation, IK, lighting and upgrade cases visible in the converter report. None of this investigation promotes the desktop preview to a complete automatic converter.
