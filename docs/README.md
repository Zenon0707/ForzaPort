# Documentation

Current starting point: [detailed consolidation and repair-provenance report](CONSOLIDATION_REPORT_2026-10-22.md) and [codebase navigation](CODEBASE_MAP.md). The new GUI has only Convert and Settings. All further real conversions and installs are user-driven GUI tests; no historical repair-script sequence is required.

Start with these current pages. The [conversion capability matrix](CONVERSION_CAPABILITY_MATRIX.md) is the authoritative feature-status reference, separating automatic conversion, installed repairs, recipe dependencies and donor fallbacks. Older investigation notes remain evidence, not instructions to replay every script.

The [universal converter plan](UNIVERSAL_CONVERTER_PLAN.md) is authoritative for development direction: one-click arbitrary FH6 imports, followed by roster-wide batch conversion. Vehicles are permanent regression fixtures; manual repairs and private recipes are ground truth for reusable passes, not the production workflow.

| Need | Read |
|---|---|
| What are we building, and what comes next? | [Universal converter architecture and priorities](UNIVERSAL_CONVERTER_PLAN.md) |
| What does a fresh conversion actually reproduce? | [Conversion capability matrix](CONVERSION_CAPABILITY_MATRIX.md) |
| Use the single-car app | [Workshop front end](WORKSHOP_FRONTEND.md) |
| What is installed and ready to test? | [Current test pass](TEST_NOW.md) |
| What changed, with evidence? | [Development log](STATUS.md) |
| Chat mode: local paths and script order | [Local development map](LOCAL_DEVELOPMENT_MAP.md) |
| Why did donor fixes regress? | [GR GT comparison and generic importer correction](GR_GT_DONOR_REGRESSION.md) |
| What is not finished? | [Readiness](CONVERTER_READINESS.md), [GR GT remaining work](GR_GT_REMAINING_WORK.md) |
| Share/export a car | [Portable export limitations](PORTABLE_EXPORT_PLAN.md) |
| Work on the code | [Contributing](../CONTRIBUTING.md) |
| Dependencies and licensing | [Credits](../CREDITS.md) |

## Adapter references

[Automatic pipeline](AUTOMATIC_CONVERSION_PIPELINE.md) · [Physics/mass](PHYSICS_MASS.md) · [Lights](LIGHTING.md) · [Upgrades](UPGRADES.md) · [Paints](FACTORY_PAINTS_AND_RECOVERY.md) · [Steering](steering-converter.md) · [Wheel diagnosis](WHEEL_MOTION_DIAGNOSTIC.md) · [FH5 KITT](FH5_KITT_DRIVING_TEST.md).

## Historical investigations

Dated notes describe specific experiments and may be superseded by later user feedback in STATUS. [Research](research/README.md), [older setup notes](archive/), [existing tools review](EXISTING_TOOLS_REVIEW.md), and [FH3 CLI review](FH3_CLI_REVIEW.md) are retained for provenance.

- [Incremental Add Car, portable registration and guarded undo](INCREMENTAL_IMPORT.md)

- [Final weekly RC1: setup, reproducible build and blockers](RELEASE_CANDIDATE.md) · [verification record](RC1_CHECKPOINT.json)
