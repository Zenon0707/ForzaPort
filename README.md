<p align="center"><img src="docs/assets/forzaport-banner.svg" alt="ForzaPort — experimental single-car conversion for Forza Horizon 2" width="100%"></p>

<p align="center">
<a href="https://github.com/Zenon0707/ForzaPort/actions/workflows/validate.yml"><img src="https://github.com/Zenon0707/ForzaPort/actions/workflows/validate.yml/badge.svg" alt="Converter validation"></a>
<img src="https://img.shields.io/badge/status-experimental-f0b564" alt="Experimental">
<img src="https://img.shields.io/badge/target-FH2%20%2F%20Azimuth-62c9df" alt="FH2 / Azimuth">
</p>

<p align="center"><a href="docs/WORKSHOP_FRONTEND.md">App guide</a> · <a href="docs/TEST_NOW.md">Testing</a> · <a href="docs/STATUS.md">Development log</a> · <a href="CREDITS.md">Credits & dependencies</a></p>

Current candidate: **0.10.2 evaluation** — a two-page GUI, manifest-aware recipient imports and user-confirmed automatic runtime/configuration preparation. Read the [detailed consolidation/repair report](docs/CONSOLIDATION_REPORT_2026-10-22.md) and [codebase map](docs/CODEBASE_MAP.md). External conversion dependencies remain required. All further real conversion/install/gameplay acceptance is performed by users through the GUI; synthetic tests do not establish gameplay readiness.

## What is ForzaPort?

ForzaPort is building a one-click, general-purpose **FH6 → FH2 vehicle converter and importer**, with eventual batch support for the entire FH6 roster. The tool is the product; individual cars are conversion outputs and regression fixtures. The current implementation is experimental and incomplete. Choose a source car, build it in staging, review the result, then export or install separately.

The [universal converter architecture and prioritised plan](docs/UNIVERSAL_CONVERTER_PLAN.md) defines development direction. The [capability matrix](docs/CONVERSION_CAPABILITY_MATRIX.md) records actual automatic support, manual repair evidence, local dependencies and donor fallbacks. Verified per-car recipes are testing oracles, not the intended production mechanism.

**A playable import is a milestone, not a promise of complete fidelity.** Materials, interior detail, lights, physics, upgrades and animation controllers each need their own translation and testing.

## What works today?

| Area | Evidence | Still in progress |
|---|---|---|
| FH6 additions | Yaris, GR GT, e-tron GT and GT3 RS have been driven in FH2 | Generic material, wheel, attachment, cabin and animation passes; existing cars are regression fixtures |
| FH5 additions | KITT loads/drives; user confirmed working pop-up headlights | Cabin appearance, scanner/pursuit controls and donor approximations |
| Build workflow | Fresh FH5/FH6 builds pass offline package checks | Broader source coverage and clean-machine dependency setup |
| Installation | Baseline checks, backups, receipts and guarded undo | Portable recipient-side registration and ID allocation |
| Whole roster | Planning preview | Bulk conversion and cumulative database composition |

[Current test details](docs/TEST_NOW.md) · [Latest confirmed versus staged work](docs/STATUS.md)

See the [documentation index](docs/README.md), [Chat mode / local script map](docs/LOCAL_DEVELOPMENT_MAP.md), and [contribution guide](CONTRIBUTING.md).

## Get started

**The newer single-car app is a local development build.** It is not yet a self-contained public converter ZIP. It needs your own game installation, source archives and prepared conversion resources. Python is included in packaged desktop builds; ModelProbe, .NET and native conversion dependencies remain separately prepared. See the [workshop guide](docs/WORKSHOP_FRONTEND.md).

The [published desktop release](https://github.com/Zenon0707/ForzaPort/releases) is an older roster-planning/package-installer preview. It does **not** contain the latest single-car conversion workflow.

For source users:

```powershell
python app/desktop.py
```

Use a dedicated test installation. Build and export do not install anything. Installation checks that the game is closed and records a rollback receipt. Existing exports require the database baseline they were built against; they are **not portable Discord installers**. [Portable export plan](docs/PORTABLE_EXPORT_PLAN.md).

## Under the hood

| Folder | Purpose |
|---|---|
| `app/` | Desktop, conversion orchestration, registration and regression tests |
| `ModelProbe/` | Model, material, geometry and animation helper sources |
| `runtime/` | Experimental native runtime source; separate licensing |
| `research/` | Investigation tools and compact evidence reports |
| `docs/` | Guides, compatibility notes and development history |
| `scripts/` | Windows desktop build instructions and bundled notices |

[Physics mass and balance](docs/PHYSICS_MASS.md) · [Integration](docs/INTEGRATION.md) · [Electric cars](docs/ELECTRIC.md) · [Paint groups](docs/PAINT_GROUPS.md) · [Build the Windows app](scripts/README.md)

## Validation

```powershell
python app/validate_all.py --output validation-results/regressions.json
```

Add `--package PATH` for a complete package audit. CI runs the Python regressions on Windows and Linux. Geometry and hash checks establish structural properties; gameplay and rendering claims require in-game feedback.

## Assets and dependencies

Game archives, databases, saves, keys and compiled helper binaries are excluded. Model conversion requires separately acquired parser/runtime dependencies; the checkout is not a standalone model-converter build. Component licensing and redistribution status are documented in [CREDITS.md](CREDITS.md).
