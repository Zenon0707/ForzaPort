# Exhaust loading regression: buffer-count repair

User confirmed the corrected Porsche exhaust now loads and works in-game. The buffer fix remains in the converter and the shared validation guards. Corrected GR GT exhaust has subsequently joined a user-authorized combined visual retest.

The user confirmed a repeat loading hang with only GR GT and Porsche exhaust attachments reintroduced. Both failed test packages were rolled back. No game was opened by the agent.

## Concrete defect

SkinBindPose.Prepare removed two Skin buffer blobs when creating a fixed rest-pose model, but left Modl.BuffersCount unchanged. GR GT declared 7 buffers while containing 5 (four vertex, one index). Porsche declared 8 while containing 6 (five vertex, one index). The prior validator checked mesh/material counts, but not buffers or vertex layouts. Geometry equivalence could therefore pass while the model still violated the loader's declared buffer inventory.

The corrected converter recomputes buffer count after removing skin buffers. Fresh conversion produces equal-size files differing from the failed versions by exactly one byte: GR GT offset 396962 changes 7 to 5; Porsche offset 180846 changes 8 to 6. Every other byte is identical. No material, vertex, index, skeleton, visibility or scene placement was changed to address this defect.

This is a demonstrated shared format defect and a strong candidate for the loading hang. Successful loading after correction still requires user confirmation; RAM usage and a header audit cannot prove runtime causality.

## Guards and evidence

- C# MaterialBindings.Validate now verifies buffer and vertex-layout counts as well as meshes/materials. Its self-test rejects stale counts.
- Python model_contract validates the same header inventory before installation, including modelbins inside car/wheel ZIPs. General package validation uses the same guard. Skin and morph buffers are included in the count.
- Regression tests cover removal of skin buffers, retained skin/morph counts, stale layouts, truncation, skeleton-only bundles, and rejection of bad loose/archived models before any installation writes.
- All 133 Python tests pass. Both original broken models fail the new C# staging guard without writing an output scene.
- All 587 modelbins in the restored Audi, GR GT and Porsche archives passed the header inventory audit. The two withheld exhaust models were the identified mismatches.
- Corrected geometry matches 37,542 GR GT and 17,988 Porsche indexed corners with zero measured position error.

## Controlled retest

Only the corrected Porsche exhaust is installed. Its three payload files and rollback backups are hash-verified; all 85 pre-existing scene bindings are preserved. GR GT is rebuilt and staged, but not installed. Glass/lamp and Audi wheel experiments remain rolled back. Original failed packages remain quarantined.

Test ordinary loading first, then Porsche exhaust visibility. A successful test permits the corrected GR GT model to be introduced separately. No changes were made to saves, database, executable, physics or animation.
