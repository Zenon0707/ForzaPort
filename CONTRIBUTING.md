# Contributing

ForzaPort is experimental. Prefer one bounded adapter change with evidence over another one-off repair script.

The product objective is a general-purpose one-click FH6 → FH2 converter, with eventual roster-wide batch support. Follow the [universal converter plan](docs/UNIVERSAL_CONVERTER_PLAN.md) and update the [capability matrix](docs/CONVERSION_CAPABILITY_MATRIX.md) when evidence changes. Yaris, GR GT, e-tron GT and GT3 RS are permanent regression fixtures, not separate completion projects.

Every vehicle-specific bug investigation must produce a structural detection rule, reusable algorithm and regression coverage. Do not introduce permanent car-name branches, archive-hash-specific recipes or manually preconfigured source mappings as production substitutes. Existing verified repairs/recipes are test oracles. A computed cache may use content hashes for integrity and invalidation, but a miss must run the same general algorithm. Fresh builds must work without installed fixture assets, custom overlay databases or a private wheel cache.

Require explicit provenance and fallback reporting for source-visible assets, identity, categories and upgrades. Keep source conversion, native approximation, offline validation, game compatibility and user-confirmed gameplay separate. Donor selection must satisfy structural constraints; camera movement alone cannot establish driver alignment. New passes must fit the shared single-job engine and eventual batch namespace/database composer, preserving installer safeguards.

## Where code belongs

- `app/convert_car.py` and `app/fh5_preview.py`: the two build orchestrators.
- `app/*_adapter.py` and focused modules: independently tested conversion/staging steps.
- `app/desktop.py`: UI controls and event handling; keep summary/report logic in `build_feedback.py`.
- `app/json_digest.py`: shared bounded JSON summariser; `tools/json_digest.py` is its compatible CLI wrapper.
- `ModelProbe/`: project-owned native-format wrappers. Upstream parsers/dependencies are separately supplied; do not add unlicensed source/binaries.
- `research/` and historical docs: evidence, not extra production entry points.

## Verification

Run `python app/validate_all.py --output validation-results/regressions.json`. Add meaningful rejection/regression tests when fixing bindings, geometry, aliases or dependency translation. Use `--package` for a fresh full staged package and retain reports outside its sealed files. Desktop changes also need the frozen app's `--smoke-test` check. Both Windows and Linux Python checks run in CI.

Preserve source archives, installed IDs and rollback receipts. Stage before install, verify byte/bone/material assumptions, and report donor retention separately from source conversion. A successful offline check never establishes rendered or driving parity.

## Repository hygiene

Commit reusable code, tests, small sanitized evidence and current documentation. Do not commit game archives/assets/databases, saves, native DLLs, private presets or absolute dependency dumps. Keep unresolved behavior in feature coverage and [TEST_NOW](docs/TEST_NOW.md), rather than calling a partial build complete. Treat [local paths](docs/LOCAL_DEVELOPMENT_MAP.md) as one developer's environment, not default paths for other users.

A larger structural cleanup remains planned: gradually split orchestration and native CLI routing by responsibility, retiring experiments only after behavior is covered. Avoid a broad rename/reformat during binary compatibility fixes.
