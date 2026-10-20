# Native window and lamp recovery — 20 October 2026

**Rolled back after a reported loading regression.** The glass/lamp and preceding wheel/exhaust passes have all been removed from the test installation using six guarded receipts. Forty affected paths match the last user-tested baseline. All experimental packages are quarantined with a build state the installer rejects. Root cause is not isolated; the captured Azimuth log identifies no failing asset. No automatic game launch or save changes occurred. First confirm baseline loading, then test one subsystem at a time. The historical offline results below do not certify gameplay compatibility.

This is an experimental development repair, not complete automatic visual conversion. No game was launched. The C-drive test copy received 31 payload files with individual backup receipts. B-drive stock files, saves, database and animation files were not changed.

## Audi glass

Sixteen source window models previously used generic `gls_clear`. Native Tesla instances distinguish windscreen, side glass and interior panes. The new `--native-window-recovery SOURCE_ZIP NATIVE_ZIP SOURCE_SHELL_ROOT FRESH_OUTPUT` stage translates those roles, preserves existing material names/IDs and scene associations, and uses the native material's visible draw flags. Source window edge, frame and omitted demister handling is unchanged. Native finish is an approximation of source tint.

**The material-only output is not installable without a shader-layout check.** The native shader audit found 56 visible-draw warnings across the first candidate: missing TANGENT4 and/or TEXCOORD4. The pinned MIT FM5 converter rebuilt the auxiliary vertex streams for these sixteen panes. Its verification preserved position-stream and index-buffer bytes and passed structural checks. A second native-input audit found zero missing visible inputs on the changed models. The existing layout repair uses fallback attributes; shader compatibility does not establish accurate reflections or source UV fidelity.

The staged reference audit now also includes light and sidemarker models. It writes candidate layouts separately; do not copy every output into a live car. Review only the intended model set and preserve the current scene and newer changes.

## Lamps

`--native-lamp-recovery SOURCE_ZIP NATIVE_CARS_DIRECTORY SOURCE_SHELL_ROOT FRESH_OUTPUT` uses native Tesla/Corrado emitter instances and their draw flags for a limited experimental mapping. Source states 15/17 share native headlamp state 17; source 0/32 use native 0/32. Side-specific state 70 is mapped only on unambiguous left/right headlamp or tail-lamp filenames. Native colours are retained. Unknown states and multifunction mirror lamps are reported and left unchanged. These are approximations, not independently verified FH6 state equivalence.

GR GT: nine material replacements across five models; eight unresolved emitter instances retained. Porsche: eight replacements across five models; four unresolved instances retained. Audi uses the headlamp-only command `--native-front-lamp-recovery`, leaving all rear lamp models and the previously added indicator material/draws intact. The Audi front pass changes nine material instances across two models; two unresolved instances retain their earlier treatment.

No projected beam geometry, Lights.bin rewrite or independent high/low-beam support is added. All 28 changed glass/lamp models pass native visible-input checks, but nighttime activation, brake/running/turn separation and lens appearance still require gameplay testing.

## Animation audit

The Porsche scene registers source steering wheel, wipers and wing at the scene root. Existing source assembly is static; moving-bone retargeting is not completed. Its source steering model contains rigid per-bone draws, so this is not solely a skinned-mesh problem. Twelve native animation files are present, but presence alone does not establish playable tracks.

The current Granny parser reports a valid header but zero decoded skeletons/animations for both Porsche skeleton aliases. Treat that as insufficient parser evidence, not proof that the game file contains no bones. No skeleton or clip writes are justified from this result. The earlier fixed exhaust attachments restore visible geometry only. Steering rotation, paddles, wipers, wing motion and driver IK are not repaired by this pass.

## Validation and next test

124 Python regressions pass. Material-ID/header guards and bounded skin-decoding self-tests pass. All installed payload and available rollback backup hashes were checked. Loose files and full car archives agree; database, scenes and existing animation bytes are preserved.

Test Audi glass at oblique angles and front-lamp emission at night, plus GR GT/Porsche front and rear lamp states. Projected beams and animation remain outstanding. Undo the latest three glass/lamp receipts before undoing the earlier wheel/exhaust repairs; stale-file guards remain enabled.
