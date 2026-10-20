# FH5 Sesto model/scene compatibility trial

FH5 is a viable additional source to investigate; it is not yet a supported end-to-end ForzaPort import. The supplied `LAM_SestoElemento_HE_11.zip` was read from the user's local FH5 installation. No original FH5 assets were changed and none are published here.

ModelProbe parsed all 68 modelbins. An explicit source-game switch now stages them with FH5 conversion settings rather than falsely labelling them FH6:

`ModelProbe --probe-source-models FH5 SOURCE.zip NEW_REPORT.json FRESH_MODEL_OUTPUT`

The result remains marked experimental/not installable. The current desktop release does not offer this trial as an FH5 car-import feature.

## Two source-specific corrections

Fifty-seven position-only shadow layouts use identifier `0xffffffff` while mesh references use the layout's list ordinal. The new policy accepts only an otherwise positional ID inventory and a single POSITION0/slot0 semantic for sentinel layouts, then assigns the observed ordinal. Ambiguous positive IDs and sentinel layouts containing NORMAL or other attributes are rejected before conversion. Self-tests cover accepted mapping, idempotence and rejection.

FH5 Mesh1.9 also stores packed positions with per-draw scale/translation that FH2 Mesh1.7 cannot retain. The initial structural conversion lost those transforms. The revised trial explicitly decodes source positions to float3 using the existing guarded position-repair stage. Source-aware XYZ normal reconstruction and unchanged index/primitive counts are checked after serialization.

The final v3 trial converts all 68 models and one scene with zero conversion errors. All 68 model headers pass inventory validation. Geometry comparison checks 1,952,787 indexed corners with zero measured position error. This covers rest positions/rigid hierarchy only; it does not prove evaluated skinning, morphs, shading, lamps or animation. Earlier trials are rejected; a successful parser/serializer alone was insufficient.

## Database remains unusable

The supplied file named `FH5 gamedbRC_decrypted.sqlite` has no SQLite header anywhere, and SQLite's read-only open fails. It was preserved unchanged. No tables, Sesto stats or upgrades have been inferred from it.

The local game executable reports 1.688.109.0 and the local crypto tool 3.3.0.0. [The tool's documentation](https://github.com/DVS-code/Forza-Crypto-Tool#fh5-and-older) lists FH5 support through 1.619.349.0; its verification section says retail FH5 was not tested. That mismatch may explain the bad result, but we have not established whether the particular failure is decryption, deobfuscation or something else. No file was uploaded to a decryption service in this investigation. The decryptor's success message is not treated as SQLite validation.

## Remaining work

Material/shader compatibility, source textures, readable physics/upgrades, registration/donor mapping, audio, lamps and animations must be adapted and checked before sealing an installable Sesto package. No FH5 car is installed by this trial. Keep this status separate from the Audi/GR GT test patches already installed in FH2.
