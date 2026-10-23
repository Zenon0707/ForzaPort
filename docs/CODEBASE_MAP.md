# Codebase map — start here

## Supported application path

| Responsibility | Files |
|---|---|
| EXE entry/hidden worker dispatch | `app/desktop.py`, `app/worker_process.py`, `app/process_runner.py` |
| Two-page GUI, user settings and logs | `app/gui.py`, `app/bundle_resources.py` |
| Request/setup validation | `app/workshop_request.py`, `app/resource_preflight.py` |
| FH6 build owner / feature coverage | `app/convert_car.py`, `app/conversion_pipeline.py` |
| Experimental FH5 build owner | `app/fh5_preview.py` |
| Geometry/scene/material helper | `ModelProbe/`; public adapter implementations, Program command dispatch |
| Native foundation and registration | `app/donor_selection.py`, `app/native_clone.py`, `app/registration.py`, `app/manufacturer_adapter.py` |
| Reusable source passes | `source_wheels`, `driver_alignment`, `steering_animation_adapter`, `cabin_locators`, `automatic_visual_upgrades`, `factory_paints`, `livery_adapter`, stock/upgrade/lighting/thumbnail adapters |
| Package seal/validation/export | `app/asset_package.py`, `app/package_validation.py`, `app/registration_delta.py`, `app/export_package.py` |
| Recipient ZIP import/transaction/undo/recovery | `app/portable_import.py`, `app/install_package.py`, `app/incremental_install.py` |
| Archive metadata and physical locale ownership | `app/zip_manifest.py`, `app/locale_layout.py` |
| Known runtime setup/config/undo | `app/game_runtime.py`, `app/runtime_config.py` |
| Opt-in generic suspension limits | `app/experimental_steering.py`, `runtime/steering/`, `scripts/build_steering_runtime.py`; independent from historical fixture hooks |
| Bounded console/report formatting | `app/build_feedback.py`, `app/json_digest.py`, `tools/json_digest.py` |
| Synthetic regressions | `tests/`; excluded from application module discovery |
| Reproducible EXE / curated folders | `scripts/build_windows.py`, `scripts/package_portable.py` |

The supported sequence is GUI → request → worker → build/coverage/seal → export or recipient Add Car → receipt. There is no required sequence of historical per-vehicle repair scripts. A gap in a pass must be fixed in that pass and tested generically.

## Test and build commands

```powershell
python tests/run.py test_zip_manifest test_locale_layout test_runtime_config
python app/validate_all.py --output validation-results/regressions.json
python scripts/build_windows.py --dist dist --work build --zip
```

Use a prepared build environment for PyInstaller. ModelProbe requires its separately supplied parser sources/.NET/native dependencies. A Git checkout alone is not a complete external-dependency bundle. No test/build command above launches FH2; do not add live target conversions to CI.

## Historical/experimental boundaries

`runtime/extra-options` is the historical custom fork. The new standard payload is the official 0.2.98 release with its matching source/provenance. Do not rebuild the old fork and call it the latest upstream runtime.

`wheel_recipe_cache`, `wheel_asset_reuse`, explicit adapter plans, installed-asset revisions and narrow repair/research commands remain evidence/diagnostic APIs. Their existence does not mean the main GUI depends on or automatically invokes them. Tests and the capability matrix distinguish them. Do not move/remove shared adapters just because their first fixture was named after a car.

Historical consolidation reports, capability audits and development-machine maps are retained locally. They are evidence for maintainers, not user setup steps. The root README describes the supported user workflow.

Driver retargeting requires the complete native pose set, including gearshift and gesture clips. No partial publication. This is not hand IK or arbitrary cabin controller conversion.
