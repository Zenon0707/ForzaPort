# Explicit static skinning previews

The normal rigid converter continues to reject animated skinned meshes. An explicit research path now audits a supported skin encoding and emits a fixed rest-pose preview. It is not automatically applied to every unsupported mesh and is not installed while the user tests.

## What passed offline

| Part | Source | Indexed corners verified | Result |
| --- | --- | ---: | --- |
| Audi e-tron steering wheel | wheel spindle and two paddle child bones; one weight per used vertex | 45426 | Static wheel/paddles converted; zero source rest-position error |
| GR GT exhaust | four exhaust bones; some blended weights | 37542 | Static exhaust converted; zero source rest-position error |
| GT3 RS exhaust | two exhaust bones with blended weights | 17988 | Static exhaust converted; zero source rest-position error |

The Audi is a promising candidate for a rigid steering attachment. The exhaust is not simply the same single-weight case: blended influences are present. The current preview freezes both at the model-root rest pose, preserving existing rigid submeshes as well. It does not produce native animated skinning.

## Guarded commands

- `--test-skin-bindpose`: bounded half-float weight/index decoding and rejection tests.
- `--skin-bindpose-probe SOURCE_ZIP NATIVE_ZIP ENTRY OUTPUT`: explicit static conversion.
- `--stage-bindpose-part OWN_FOLDER SOURCE_ZIP ENTRY CONVERTED_MODEL OUTPUT`: stage a scene attachment beside live files. Never installs.

Accepted source encoding is DXGI R16G16_FLOAT (format 34), with one to four weight/bone pairs per vertex and matching stride/sub-element metadata. Every referenced index is bounds checked; weights must be finite, within 0..1 and sum to one within the bounded half-float rounding allowance (0.00025 per influence); nonzero bone indices must be integral and in range. Only identity model-root skin draws are accepted. Unknown formats, indexing conventions, transforms and ambiguous scene visibility fail closed.

No changes are made until the full referenced-vertex audit passes. The explicit static conversion removes skin buffers and resolves draws to fixed geometry, restores decoded source positions/normals, uses native material approximations and validates serialization. A separate checker compares every indexed triangle corner and source rigid-root transform, with zero position error in all three real examples. This proves stored rest geometry, not runtime skin matrix evaluation.

The stage command requires identity source scene placement, preserves source LOD/draw masks and current car identity, and adds one source-shell model without replacing other existing models. Already-linked parts are refused. New scene/model files remain offline for a future fit test.

## Remaining work

The steering preview is fixed: no wheel rotation, paddle actuation, driver IK or hand-position correction. A moving wheel needs a verified local coordinate/pivot conversion and native steering-bone attachment, potentially a narrow bind retarget. Simply attaching model-root vertices to the native steering bone would transform them twice or rotate around the wrong pivot. Exhaust flex likewise requires actual bone/skin support or a deliberate fixed fallback.

Exact materials and source texture behavior are separate from rest geometry. The preview must be checked in cockpit/exterior views before installation or release. Existing live test packages do not contain these newly staged parts.
