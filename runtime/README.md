# Runtime boundary

The current portable candidate targets the exact Azimuth 0.9.10 host and **official Extra Options 0.2.98**. Release hashes and source provenance are in docs/CONSOLIDATION_REPORT_2026-10-22.md. Official files are staged during packaging, not rebuilt from the historical fork below.

`extra-options/` preserves the older custom 0.2.88 source and its license. It includes experimental fixture-specific steering/anti-lag hooks and additional routing/remap code. It is historical evidence, not the default production runtime. No new per-car runtime conditionals are permitted as converter fixes.

The app's version-aware runtime setup and INI changes live in `app/game_runtime.py` and `app/runtime_config.py`. ZIP registration is an installer responsibility (`zip_manifest.py`), not something to paper over with another runtime hook. Runtime installation/update is a user-confirmed GUI operation with backup/undo. Do not overwrite vendor Azimuth executables or TLS helpers.
