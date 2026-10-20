Latest follow-up: GR GT DRLs and reverse are user-confirmed, but brake lights and forced main projectors fail. Native GT86 DRL15 and projector17 are separate roles. The current installed test and Audi bar LOD mismatch are documented in [neutral finish and lamp-role tests](FLAT_WHEELS_AND_LAMP_ROLES.md). Earlier staged/installed notes below are historical.

# Lighting feedback follow-up — staged, not installed

User confirmed normal loading, GR GT exhaust, Audi glass and front lamps, and GR GT/Porsche rear lamp improvements. Audi reverse is missing too; the earlier statement that all Audi lamps worked was corrected. GR GT front lamps, indicators and reverse lights remain incomplete. The pale Audi centre lightbar is a surface/finish issue separate from its working emission channels. Audi moving-wheel fallback has not received explicit confirmation in this feedback.

## Findings and staged overrides

- GR GT source front emitters were mapped to native 17. Its actual GT86 donor headlamp instances use 15. A staged override uses those donor instances and draw flags for the two front models; runtime effect remains to be tested.
- GR GT and Porsche have explicit source reverse state 1. The native Corrado tail-bulb instance also has state 1 with white diffuse/emissive values. The staged patch maps the corresponding centre-lamp materials to that template. Activation still needs gameplay confirmation.
- Audi centre-lamp material 0 has a red colour override but references `gls_clear`. Native library defaults for that shader do not declare the colour parameter. `gls_red` does declare it and provides a native red default. The staged lens override changes that material to `gls_red`, using transparent colour draws, without touching the working running/brake emission material.
- Audi has no equivalent explicit reverse-state instance in the inspected emitter inventory. A small isolated lower centre-lamp surface (material 5, source multifunction 70) is staged with the native white reverse template as a hypothesis. It is not a verified source role. Other Audi emission materials/draws are preserved byte-for-byte after canonical serialization.
- GR GT has dedicated amber mirror emitter instances, separated into left/right models. These receive explicit native 21/20 overrides. Front/rear masked indicator segmentation and Porsche's shared masked indicator geometry remain unresolved. No whole-lamp amber overlay is claimed to solve them.

## Converter policy

The generic emitter adapter now accepts explicit tail reverse state 1 and refuses to assume that source multifunction state 70 is an indicator merely from a left/right filename. Known donor exceptions use a reviewed override plan rather than silently changing every lamp. It also no longer silently maps source 15 to native 17: channel 15 requires donor-specific review and an override. Remaining channel assumptions are not universal state equivalence.

`--lamp-feedback-plan PLAN_JSON` stages explicit material/donor overrides into a fresh directory. Native template channel is checked against the plan. Duplicate targets, unsafe paths, missing material IDs and mismatched donor channels are refused. Geometry buffers and all untargeted blobs are checked before and after readback. The lens override is restricted to the reviewed clear-to-red transition. This is a development staging command, not automatic masked-light translation.

## Verification

Seven changed models pass material/header and native visible-shader-input checks (Audi one, GR GT five, Porsche one). All geometry buffers and untargeted blobs are preserved. A negative test rejects an incorrect native channel before writing output. All 133 Python regression tests pass. Three sealed packages pass installer verification, but no new live files or saves were changed and the game was not opened.

Next runtime test: GR GT front lamps; reverse on all three cars; GR GT mirror indicators; Audi lightbar appearance with running lights on/off. The Audi reverse role and other indicator masks remain explicit open questions.
