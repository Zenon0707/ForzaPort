# Latest checkpoint — 20 October 2026

This page describes local development, not the older downloadable desktop release. Gameplay confirmations below come from the user; automated checks do not establish a runtime fix.

## Installed and waiting for gameplay feedback

- Audi and GR GT rims now use a native matte-black finish. Every nonmaterial wheel blob is byte-identical; no geometry, morph, LOD or animation edits. Prior coloured/metallic/satin attempts were not satisfactory.
- GR GT main rear bar/outline is running channel32; smaller side regions are brake0. Overlapping indicators deferred by request. Working front lamps and reverse preserved.
- Fourteen files and rollback backups verified; database unchanged. [Test details](MATTE_WHEELS_AND_REAR_REGIONS.md).

## Latest user confirmations and open problems

- GR GT front lamps now work; preserve their separate DRL15/projector17 roles.
- GR GT wheel motion works; finish still failed before this matte test.
- Audi glass, front lamps, two-speed EV operation and thumbnail previously passed; wheel finish remains under investigation.
- GR GT/Porsche corrected exhausts load/render. Porsche cockpit fidelity, complete upgrades and animations remain open.
- Yaris factory colours/vinyl/carbon and tested steering restoration remain the working baseline.
- ForzaPort is not an unattended arbitrary-car converter. Desktop UI installs/undoes sealed packages but does not build full conversions.

## FH5 investigation — staged only

The supplied Sesto archive parses and stages 68 models plus one scene. FH5 shadow-layout IDs and packed position transforms required explicit handling. Final geometry checks cover 1,952,787 indexed corners with zero measured position error. Materials, textures, registration, physics and animations are not yet a playable import. The supplied database output is unreadable as SQLite, with a game/decryptor documented-version mismatch. No Sesto installed. [FH5 evidence and limits](FH5_MODEL_TRIAL.md).

No game has been launched by the agent. Original FH5 files and the clean B-drive FH2 copy remain untouched. Game assets, decrypted database contents and keys are not committed.
