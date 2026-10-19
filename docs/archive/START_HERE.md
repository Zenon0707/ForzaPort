Desktop preview: start Launch_ForzaPort.cmd. See DESKTOP.md for roster modes and undo limitations.

# ForzaPort 0.9.0 — integration and validation

See [INTEGRATION.md](../INTEGRATION.md) for the current adapter workflow, example policies and limits. Live game files are unchanged by these offline builds. Steering is mapping-only for new cars; experimental anti-lag is not installed by the converter.

The older notes below record earlier development stages.

# ForzaPort 0.8 — donor-based test vehicle builder

This download accepts a source car ZIP whose basename matches its source database MediaName. It builds an independent FH2 registration and staged database, packages the donor vehicle, optionally replaces the first source bonnet, and provides a backup/rollback installer. This is a prototype to develop the universal importer. It does NOT yet translate the full source car, source physics or all upgrades. Runtime drivability is unproven until each package is tested. The previous GR GT driving-visibility fix still awaits game testing.

Requires Windows, Python3.11+, .NET8 and the existing tested FH2/Azimuth loose-file override setup. The archive includes the conversion tool and scripts, but no source car archives, source databases, FH2 game assets or runtime hook DLL. A completely unmodified FH2 install is not a supported installation target.

## Build

Extract this download to its own folder. Open a terminal there. Replace quoted paths below with your local files. Source ZIP basename must match Data_Car.MediaName. --media-name must be a new unique identity for each import.

```powershell
python convert_car.py --source-database "C:/Source/gamedbRC.decrypted.sqlite" --source-zip "C:/Source/TOY_Scallop_26.zip" --test-root "C:/FH2-Test" --media-name ZZ_MyGRGT --name "GR GT Prototype" --output "C:/Ports/GRGT-test"
```

Build only reads the game/source inputs. It creates output/package and output/port-plan.json, and verifies the package. It does not install or launch. Existing output directories are refused. --baseline-only keeps the complete donor visuals; --part selects a different supported rigid source part. The first-piece scene binding currently targets a stock hood; other roles need an adapter and may be refused. Not every source format is supported: explicit failure is preferable to a silently broken package.

Electric sources are detected from List_EngineConfig.EngineConfig=E and automatically use native Tesla Model S (TES_ModelS_14). No combustion fallback is allowed for electric sources. Combustion defaults to GT86; --donor-id can select another installed native donor. Hybrids need a dedicated strategy. Source year and purchase price are imported. Donor make/stats/mechanics remain and the generated entry is a prototype. Do not mistake Tesla donor mechanics for an exact imported e-tron powertrain.

## Install after closing the game

```powershell
python install_package.py install --package "C:/Ports/GRGT-test/package" --test-root "C:/FH2-Test"
```

Installer verifies source/dependency hashes and the unchanged target DB, creates backups and a receipt, and writes only the reviewed package paths. It refuses stale packages, existing identities, concurrent installs and a running game. A second import must be built against the latest installed DB. It never edits saves or launches the game. Start the game yourself and check autoshow, wheels, driving visibility, upgrades and cameras.

## Roll back

Use the exact receipt path printed during install:

```powershell
python install_package.py rollback --receipt "C:/FH2-Test/_forzaport-backups/PRINTED-IDENTITY/receipt.json" --test-root "C:/FH2-Test"
```

Rollback refuses files changed by later work; unwind newer installations first. Do not delete receipts/backups or remove an installer lock while work is running.

## Validation for this release

The GR GT source archive completed the v0.7 entry point end to end and produced a verified package. Three donor-policy tests pass; prior seven installer and three packaging fixtures pass. Native donor geometry buffers were byte-exact across139models in the GT86 regression. These are offline checks, not proof that all600+cars will drive correctly. Tesla policy is tested; source EV model integration is not yet tested. See README.md for the historical backend notes.


## Audio and paint updates in0.7.1

Paint bindings use native slot bit masks rather than raw material IDs. Source engine names are independent of sound donors. audio_adapter.py chooses native approximations and convert_car.py records plans for source swap engines; source engines are not yet applied to donor-only mechanical prototypes.

Optional offline audio investigation:

```powershell
python audio_probe.py --audio-root "B:/SourceGame/media/Audio" --media TOY_YarisGR_21 --output "C:/Ports/Yaris-audio"
```

The probe records engine/intake/exhaust tier choices and sample archive inventory. --extract-samples attempts representative decoding using a locally installedffmpeg where supported. Current Yaris archives use ZIPmethod22 and cannot yet be decoded by this backend; the report marks ARCHIVE_DECODER_REQUIRED. No source audio is installed by this command. Exact FH6 playback and sound changes with installed upgrades require further work.


## Experimental full rigid exterior in0.8

Append --rigid-shell to the normal convert_car.py build command. It converts candidate rigid source parts, verifies indexed source geometry, resolves stock source-scene selections and assembles a static exterior with native donor interior/wheels/physics/cameras. Skinned parts (GR GT exhaust), unsupported roles and unbaked scene transforms are explicitly withheld in output/rigid-shell/shell-report.json. Part failure does not silently become a success: inspect that report before installing. This is a visual integration prototype, NOT a complete vehicle conversion. Source lamps, wheel placement, interior/animation, source collision/mechanics/upgrades and distanceLODs remain pending. The output package uses its own identity; never manually put its carbin into a differently registered car.

GR GT validation:82rigid parts pass;49stock exterior models selected;508packagefiles;16policy/packaging/installer fixtures pass; mismatched source archive is rejected. The shell candidate is not runtime-tested or installed. Existing bonnet prototype paint/wheels/driving visibility are user-confirmed. Live audio was not heard and no game was launched during this work.


##0.8.1 identity guards

An installed source is registered in TEST_ROOT/_forzaport-imports.json. Rebuilding that source as a new identity is refused before output is created. This prevents autoshow clutter; it is not an in-place update implementation. --allow-duplicate-prototype explicitly opts into a separate experiment. Stale registry entries do not block a build if their car/media no longer exists. Installer records source identities after successful installation. Source manufacturer codes now map to existing native makes rather than blindly keeping the donor make; missing source logos/brands are reported as requiring assets.
