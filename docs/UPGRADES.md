# Supported upgrade calibration

The development CLI can calibrate existing native mechanical choices against source tiers. `convert_car.py --auto-upgrades` applies this during a fresh isolated conversion. `prepare_upgrades.py` builds a guarded update package for existing own entries; it does not install or launch the game.

Stock choices match by stock status; other choices match by level. Existing Yaris custom levels use their established level-minus-100 aliases. Missing or ambiguous source tiers retain their native calibration and appear in the report. This does not create every source upgrade menu.

Supported shared scalar fields cover brakes, springs/dampers, anti-roll bars, body weight, tyre widths, clutch, differential, driveline, transmission, compatible engine components and motor parts. Spring, anti-roll and torque-curve dependencies are cloned into isolated rows. Existing tyre choices use the tyre adapter. Part IDs, owners, stock flags, levels, prices and visual links remain stable. Unsupported source-only fields are not emulated. Shared target owners and incompatible engine families are rejected.

On 19 October 2026, the C-drive test received 190 existing mechanical choices and 18 tyre choices across Yaris, GR GT, e-tron and 2023 GT3 RS. These are processed existing rows, not newly added choices. Runtime upgrade behavior awaits testing. Rear steering, selectable spacers, generic drift-angle support, swaps and body kits are outside this pass. Existing tested Yaris drift runtime was retained.

The installer checks an exact baseline, scoped database changes, integrity and any rebuilt own archive against its loose files and overlay. It backs up changed files and verifies installed hashes. Undo the newest receipt first; later file changes block restoration.

## Thumbnails and dark trim

Native thumbnail cloning now follows the donor URI's DLC bucket rather than assuming RC0. Own references point to the copied RC0 assets. Fresh conversions may use explicit `--thumbnail-archive` and `--thumbnail-hires-archive` source inputs with the texture runtime. The source Big image also supplies the Small alias without resampling. Source texture encoding and tiling are validated.

The installed Porsche uses its source 2023 thumbnail. Its wing's artist-tagged dark plastic slot uses a charcoal rough-plastic approximation. The generic material rule applies only to dark, explicitly plastic-tagged anodized-material slots; bright metals retain their mapping. This is not a carbon-weave reproduction. Geometry buffers are unchanged.
