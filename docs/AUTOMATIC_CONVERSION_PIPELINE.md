# Automatic conversion pipeline checkpoint

## Current direction and status

This historical checkpoint is not the current architecture specification. Follow the [universal converter plan](UNIVERSAL_CONVERTER_PLAN.md) and [capability matrix](CONVERSION_CAPABILITY_MATRIX.md). Existing adapters remain useful, but private recipes and named profiles must become generic detected conversion passes. Historical test counts and app limitations below describe their original checkpoint, not current release capabilities.


The objective is one repeatable source-car build, rather than per-car patches. This checkpoint adds orchestration and a tested source-aero path; it is not a complete unattended converter.

## One supported-build recipe

`app/convert_car.py --all-supported` enables existing source shell/cabin, stock powertrain/geometry/mass/class translation, projected-beam colour, native audio approximation, mechanical upgrades, supported source aero, factory paints and vinyl-mask adapters. It requires an explicit display name, source materials archive and texture runtime. Thumbnails additionally require the source thumbnail archive. Unknown layouts/topologies fail instead of inventing values. `--tool` selects a locally built ModelProbe DLL and is passed through the conversion subprocesses. The desktop preview still does not provide this complete build flow.

Each build writes `conversion-coverage.json` and records coverage in package metadata. Registration, names, showroom, geometry, materials, interior, powertrain, handling, PI, driver, mirrors, lights, mechanical/visual upgrades, factory colours, vinyl masks, thumbnails, audio, animations and displays have separate entries. Staged results, approximations and missing implementations are distinct. A completed build process is not a complete or runtime-confirmed car.

The all-supported recipe has configuration/regression tests but has not yet been validated end-to-end with every feature. Its automatic source-visual subpipeline has completed a real GR GT offline smoke run.

## Source visual upgrades

`automatic_visual_upgrades.py` reads source conditional branches, converts exclusive rigid front-aero/rear-wing models, checks source geometry equivalence, stages source database choices and isolated aero dependencies, removes unsupported donor choices, and builds the matching native conditional graph. Shared stock shell models remain in place; source race-only additions appear with their corresponding choices.

This supports stock-body front aero and rear wings. Other body kits, alternate body-owner graphs and unsupported animation/skinning remain explicit gaps. A matching manufacturer or level is not proof of converted geometry. Unsafe external paths and nonidentity scene transforms are refused.

The installed GR GT pass has two source choices, three model files, and 181,056 verified indexed corners with zero measured rest-position error. It adds two upgrade rows and two aero rows; a narrow audit proves all original database rows are retained. Materials are native approximations. Source-only off-throttle/braking aero fields are not represented. Gameplay rendering, menu operation and handling still need user confirmation.

The planner also fixes a casing bug: `CarBodyID` and `CarBodyId` now both resolve as body-owner columns, so body upgrade tables are included in the inventory.

## Remaining work

Driver placement and native animation branches need source-derived transforms and bounded retargeting. Mirrors need a validated render/material adapter. Exact individual lamp channels and masks exceed projected-beam colour matching. The source dashboard failed its combined runtime test; a minimal native display remains a separate staged experiment. Broader visual kits and mechanical choices beyond existing compatible tiers need their own adapters. Owned-car PI remains separate from semantic catalogue PI.

All 161 Python tests pass. The C# tool builds. No game launched by the agent, saves untouched, and no source game assets or unlicensed native dependencies are included in the repository.
