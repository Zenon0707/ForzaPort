# ForzaPort 0.9.0

Source-aware experimental FH2 vehicle conversion. Read [INTEGRATION.md](INTEGRATION.md) for factory colours, body-mask normalization, isolated tyre graph import and validation. Steering mappings for new cars remain offline plans; existing Yaris runtime tests are separate. No game assets, saves or compiled tools are stored in this repository.

# ForzaPort — source review snapshot

Experimental source-aware conversion tools targeting a local FH2 test installation. This snapshot contains project Python/C# source only. No game assets, databases, saves, decrypted audio, SDK/runtime binaries or credentials are included.

Start with a private repository while the conversion API and dependency provenance are stabilized. No remote repository has been created or published.

The C# helper currently builds in the existing workspace against third-party parser/conversion sources and local runtime dependencies. Those dependencies and compiled tools are deliberately omitted from this snapshot; this is not yet a standalone buildable release. Audit their licenses/provenance and document pinned acquisition before publishing a reproducible build. No project license is selected on the owner's behalf.

Native FH2 sound approximations are the default. Remote audio decryption research is excluded. Back up a dedicated test installation; installers retain stale-file/hash guards and rollback receipts. Runtime graphics, animation, upgrades, palettes, livery and championship integration remain incomplete.

## Confirmed conversion findings

- Source factory colours and carbon appearance user-confirmed.
- Normalized livery masks user-confirmed.
- Drift steering with explicit stock restoration user-confirmed. See docs/steering-converter.md.
- Rally/offroad adaptation user-confirmed improved; exact terrain physics parity remains incomplete.
- Anti-lag has a Yaris stock-engine experimental spool-retention test; source fidelity and native effects remain unverified. See docs/anti-lag.md.

GitHub CLI authenticated; source updates can now be committed.
