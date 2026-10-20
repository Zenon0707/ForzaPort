# Neutral wheel finish and separate lamp roles

User feedback after the complete-wheel pass: Audi inserts green; GR GT motion now works but the rim finish is still wrong; GR GT DRLs work while forced main headlights do not; GR GT has no brake lights; Audi centre lightbar glitches while moving. Main lamps have not yet been tested in darkness. Porsche/Yaris wheel finishes remain satisfactory.

## Wheel finish policy

The previous code copied source wheel shader property `0x38B56360` into native painted-metal colour. The Audi source has a conspicuously green value on insert material 5, matching the new green result. This establishes that the recipe propagated that value; it does not prove that this property is the intended visible base colour for every source wheel, or that multiple editable paint groups caused the symptom. That recipe now fails closed instead of emitting another coloured candidate.

The explicit `--wheel-flat-finish INPUT_MODEL NATIVE_PORSCHE_WHEEL_MODEL 2 FRESH_OUTPUT` stage uses the native Porsche stock wheel's `wheelmaterials/aluminum_machined_satin` material instance. All decorative rim slots receive the same texture-free instance; per-slot IDs/names and geometry remain intact. It deliberately drops coloured inserts, carbon detail, badges and source multilayer finishes. Existing native blur and cavity materials are excluded. The complete wheel draws, size/profile morphs, positions, indices, controller names and blur selection remain unchanged. This flattens shading, not topology or animation. Porsche/Yaris assets are not changed.

Only the verified native satin shader is accepted as a template. The wrong-template negative test fails before output creation. Readback is idempotent and preserves the geometry/morph fingerprint. The source-colour recipe remains rejected. This is an explicit CLI stage; arbitrary-car automatic finish classification is not yet implemented in the desktop app.

## GR GT: DRLs, projectors and brake lights

Native GT86 headlamp bulbs use channel 15, whereas its separate `lbk_litprojector_001` material uses channel 17. The earlier statement that the donor simply used 15 was incomplete: its roles must be kept separate. The working GR GT emitter slots 6/7 retain DRL 15. Source projector-lens slot 4 now uses native GT86 projector material 8/channel 17. Lens slot 5 retains its corrected transparency. This tests main-lamp surface activation; projected beams are not newly implemented.

GR GT main side red emitters (slot 4) and centre red emitter (slot 3) previously used native running channel 32. They now use native Corrado brake channel 0 and red defaults. Working reverse slot 2/channel 1, indicators and other materials are preserved. Running and brake behaviour still need user testing; no exact source multifunction mask decomposition is claimed. Generic source-state 32-to-native-32 guessing is disabled, just as donor-dependent source15 guessing was disabled earlier.

## Audi lightbar LODs

The red cover (slot 0) has draw coverage only through LOD2, while centre emitter slot 4 survives through LOD5. That emitter previously used white native running-channel defaults. It now uses a native red running-channel-32 instance across all existing emitter LODs. The cover geometry and its LOD flags are unchanged. This addresses a concrete LOD colour mismatch; whether it resolves the reported speed glitch remains unproven. Other Audi lamp states and reverse materials are untouched.

## Installation and validation

Seventeen payload files are installed in the C-drive development copy with guarded rollback receipts (Audi seven, GR GT ten). All payload/backup hashes, untouched dependencies, database identity and rebuilt archive equality verify. Eight distinct changed model types have no missing visible shader inputs. No geometry, physics, database, animation or save changes were made, and no game was launched.

Retest both rim finishes stationary/moving; GR GT DRLs versus forced/night main headlights; GR GT tail/brake lights and reverse; Audi bar at speed/distance. Rendering remains runtime-unproven. The clean B-drive copy is untouched.
