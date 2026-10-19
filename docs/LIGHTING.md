# Independent lighting conversion: required contract

The target is an explicit per-car, per-model/material-slot map, not one global lamp tint or emissive substitute. Current experimental mappings are incomplete; this is not a declaration of one-to-one lighting support.

Keep these independent channels separate: left/right projected low beams, high beams where supported, visible front emitters/DRLs, left/right indicators, rear running lamps, brake lamps/CHMSL and white reverse lamps. Clear/red outer lens materials are separate from all of those controls.

## Evidence and remaining gaps

The user confirmed e-tron rear projection/brake lamps and front indicators in the current development test. The e-tron lightbar and front emitters were incomplete, projected front beams were not visibly confirmed, and glass covers were opaque. The latest installed visual candidate clears covers and tests previously unmapped emitter states; independent behavior still needs testing.

Source emitter states 16/17 have been mapped to native indicator candidates 21/20; rear brake state 0 and reverse state 32 have working evidence on the e-tron. Source 13 to native 17 and source 70 to native 37 remain experimental role-specific hypotheses. Do not apply these hypotheses as universal meanings or mark all source states supported.

A source lamp inventory was generated separately for e-tron, GR GT and GT3 RS, retaining individual model paths, material IDs and source states. Every unmapped slot must remain visible in the compatibility report. Compound/texture-driven emitters may need separate geometry/material routing.

Projected beams depend on native Lights.bin and LightPresets definitions, positions, masks and activation. An emissive material changes visible geometry, not road illumination. The current RGB-only adapter rejects the Tesla preset's incomplete per-row colour overrides; inherited defaults must be resolved before extending that adapter. Do not invent fields or overwrite all presets, including brake/indicator colours, to make one beam work.

## Regression matrix

Test lighting on/off and day/night, brake pressed/released, reverse selected/deselected, left/right indicators separately, and both front/rear views. Check each combination for unrelated activation: brake input must not light front lamps; indicators must not flash the opposite side or lightbar; reverse must remain white without forcing running/brake lamps on. Verify road projections separately from visible bulbs and lens colour. Preserve known working channels while replacing only the explicitly mapped slots.

Selectable spacers are deferred. Rear steering remains a separate unconfirmed native feature. Neither should be approximated through lighting or unrelated handling changes.
