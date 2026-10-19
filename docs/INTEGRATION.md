Source checkout: run the examples below from the `app/` folder.

# Converter integration 0.9.0

The source-aware builder supports `--adapter-plan PLAN.json` and `--texture-runtime PATH`. This stages an explicit set of adapters before sealing and verifying the package. It does not install, launch or change the test game. Existing commands without an adapter plan retain their baseline behavior.

For an already-built full new-import package, use:

```powershell
python integrate_car.py --package C:/Ports/base/package --source-database C:/Source/gamedb.sqlite --source-zip C:/Source/TOY_YarisGR_21.zip --plan profiles/yaris-adapters.example.json --output C:/Ports/integrated --tool tool/ModelProbe.dll --texture-runtime C:/Tools/texture-runtime
```

Edit the example paths and policies first. Native car templates must match the donor archive used to register this package. Recipe selection, colour class, metallic intent and level mappings are explicit; unknown layouts and absent choices are refused. The standalone command copies its input to a fresh output and leaves the input intact. Failed adapter builds remain incomplete and cannot be installed. Paths in JSON are relative to the current working directory or absolute.

## Integrated adapters

- Livery: six unsigned BC4 body masks. The verified2048x1024 layout is accepted only if every decoded pixel in the right half is zero. Crop compressed blocks without recompression and translate X-origin/left/right by+512.1024x1024 body masks pass through without translation. Native texture roundtrip checked. Glass vinyl, mipmapped/unknown atlases and new-model paint UV fidelity withheld.
- Factory colours: source palette order/preview/base RGB and own-car Combo_Colors rows; explicit native finish recipes. Native primary mask mapping is checked by ModelProbe. Source secondary paint groups remain unchanged. No inference from filename alone chooses a finish/class. Colour exceptions require a dedicated policy.
- Tyres: source compound scalars/representable curve graph imported into new isolated IDs for explicitly mapped existing target choices. Existing selected part IDs and native shared curves retained. No exact source terrain/carcass claim. New tyre menu choices/geometry are not guessed.
- Steering: emit a complete target-part to source-limit/profile mapping with stock/default restoration. This is a PLAN ONLY for new cars. The experimental installed Yaris DLL still contains its dedicated adapter; there is no generic runtime mapping reader yet.

## Validation gates

Payload paths/hashes/sizes, duplicate casing, unsealed files, exact loose/archive file lists and bytes, own scene presence, explicit own-car resource references, undeclared external car references, unique car identity, own part IDs/menu joins, tyre compound/curve graph references and SQLite integrity. Known native donor AO/library carryovers are listed separately. Other vehicle rows/shared native dependencies are compared to the staged pre-adapter database. Installer checks the completed adapter report hash and reruns package validation.

The validator is not a general binary scene parser and does not prove window/body variant membership, material shader correctness, physics fidelity or runtime drivability. Source geometry import, binary scene integration and every new car still need their own review/testing. A valid package can deliberately remain a donor-based prototype. Anti-lag, full sound conversion, championship expansion and animation retargeting remain outside these adapters.

## Verified offline run

53 isolated tests passed. A real Yaris-source/GT86-baseline offline package passed six mask conversions, three source colours, five tyre choices/59 copied curve dependencies and a five-choice steering mapping.405own assets and412payload files matched loose/archive contents. No installation or game launch. This establishes adapter mechanics, not source Yaris geometry on that donor baseline.

For source builds, ModelProbe requires the separately documented parser sources and pinned dependencies. The local converter distribution includes the existing helper binary; the GitHub source tree does not bundle compiled tools or proprietary game data.

## Automated regression and career research

See [VALIDATION_AND_CHAMPIONSHIPS.md](VALIDATION_AND_CHAMPIONSHIPS.md) for the validation runner and read-only category audit.

## Required stock mass and geometry

Every full source shell now stages [physics mass and centre of mass](PHYSICS_MASS.md), independently of optional source engine calibration. Missing or ambiguous stock physics mass blocks the full conversion. First-piece/baseline diagnostics are excluded.
