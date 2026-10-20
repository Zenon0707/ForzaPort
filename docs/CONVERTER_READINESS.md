# Converter independence

ForzaPort is intended to automate a complete conversion, but it is not yet independent for arbitrary source cars. Successful demonstrations on these four cars do not establish universal model/material/lighting/animation compatibility. The released desktop preview also does not automatically contain the latest source/CLI work.

Established adapters automate registration, supported stock powertrain/gears, mass/geometry data, supported upgrades, known factory palette profiles, thumbnail handling and donor audio selection, together with staged installation and rollback. They still require actual source/native inputs, supported schemas/profiles and validation. Unsupported cases must remain visible in reports.

Lamp state mapping requires donor-specific evidence. GR GT's actual GT86 donor uses front channel 15, whereas an earlier generic mapping selected 17. The generic adapter now refuses to silently translate source 15 to native 17. Explicit reviewed donor overrides are available through the lamp feedback plan; other channel assumptions still need checking on fresh cars. Masked multifunction state 70 is not automatically an indicator. Generic animation/skinning retargeting and source wheel motion/material compatibility remain incomplete.

The permanent skin-freezing buffer-count fix updates the model inventory after skin buffers are removed. Shared C# and Python guards reject stale buffer/layout/mesh/material counts, including modelbins inside archives, before installation. These guards apply beyond the exhaust test; runtime compatibility still needs gameplay confirmation.

Current development should be described as automated conversion with supported profiles and explicit exceptions, not an unattended whole-roster converter. Completing donor-channel discovery, masked lighting, animation retargeting and wheel motion/texture translation is required before making that claim.
