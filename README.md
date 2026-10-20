# ForzaPort

Experimental tools for bringing newer Forza vehicles into an FH2 test installation.

## Start here

**Want the app?** Download **ForzaPort-Desktop.zip** from [Releases](https://github.com/Zenon0707/ForzaPort/releases), extract it, and double-click **ForzaPort.exe**. Python is not required for that build.

The **published desktop release** currently scans source databases, previews Add / Merge / Replace roster plans, and verifies, installs or undoes an existing sealed single-car package. Whole-roster conversion and merge/replace installation are still in development. That older EXE does not build car conversions. A newer **local development workshop preview** focuses on single-car FH6 builds, experimental FH5 donor-based builds, and separate package export/install; it is not yet the public release. [Workshop capabilities and limits](docs/WORKSHOP_FRONTEND.md).

Use a dedicated test copy. Installation records backups and undo receipts; later file changes block undo. [Desktop guide](docs/DESKTOP.md).

Current development test: **2023 Porsche 911 GT3 RS**, with e-tron/GR GT stock calibration updates. [What to test and known limits](docs/CURRENT_TESTS.md). These changes are not included in the older desktop preview release.

**Latest development checkpoint:** [installed tests, confirmations and FH5 research](docs/STATUS.md).

## Project status

| Area | Current state |
| --- | --- |
| Yaris factory colours, carbon and vinyl masks | Confirmed in game |
| Drift steering and stock restoration | Confirmed in Yaris tests; generic runtime integration pending |
| Rally/offroad tyres | Adapted and tested; exact newer-game terrain parity unproven |
| Anti-lag | Coming soon — excluded from the initial release scope; shift boost loss unresolved |
| Electric cars | e-tron GT two-speed gears confirmed in game; exterior/material fixes under test |
| Championships | Category/campaign audit available; no career expansion installed |
| Whole roster | Planning UI; individual conversion coverage remains incomplete |

## Find your way around

- [Desktop and undo](docs/DESKTOP.md)
- [Converter integration](docs/INTEGRATION.md)
- [Stock physics mass and centre of mass](docs/PHYSICS_MASS.md)
- [Static skinning previews](docs/SKIN_BINDPOSE.md)
- [Validation and championship research](docs/VALIDATION_AND_CHAMPIONSHIPS.md)
- [Electric conversion](docs/ELECTRIC.md)
- [Body paint groups and model repair](docs/PAINT_GROUPS.md)
- [Interior and moving-model test](docs/FULL_MODEL_PASS.md)
- [Initial release scope and current tests](docs/RELEASE_SCOPE.md)
- [Credits](CREDITS.md)
- `app/` — Python converter, desktop, profiles and regression tests
- `ModelProbe/` — C# model/material helper sources
- `runtime/` — native experimental runtime source and its license
- `research/` — executable investigation tools
- `scripts/` — Windows app build instructions

## Developers

Run `python app/validate_all.py --output validation-results/regressions.json`. Add `--package PATH` to audit generated packages. GitHub runs the regressions on Windows and Linux.

For the Python UI, run `python app/desktop.py` or use `Launch_ForzaPort.cmd`. To build the Windows EXE, see [build instructions](scripts/README.md).

The desktop and tests run independently of ModelProbe. Full model conversion still requires the helper and its separately acquired parser/runtime dependencies; the source checkout is not yet a standalone model-converter build. Game assets, databases, saves, decryption keys and compiled helper binaries are not included. Component licenses remain separate; see [credits](CREDITS.md).
