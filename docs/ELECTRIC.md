# Electric prototype: Audi RS e-tron GT

The source database identifies `AUD_Etron_18` (ordinal 3359) as a 2021 electric car, with two forward gears. The native electric baseline is `TES_ModelS_14` (2101). Filename year suffixes are not reliable display years.

Both databases have `Data_Motor`, `List_UpgradeMotor`, `List_UpgradeMotorParts` and the same torque-curve schema. Electric cars do not use `List_UpgradeEngine`; an empty engine-owner list is valid. Native cloning now isolates motor ownership as well as drivetrain ownership.

`app/electric_adapter.py` stages a new database: it allocates fresh motor and torque-curve IDs, preserves native motor media/audio references, imports source stock motor values, clones native motor-part choices onto the new motor, and applies the source stock transmission values. Shared drivetrains are refused. Powertrain mappings use drive type and placement semantics. Original databases remain read-only.

For this source: reverse -3.9, first 3.9, second 2.05, final drive 4.0, shift time 0.02 seconds, motor redline 16000 RPM. `Data_Car.NumGears=2`, but the transmission row uses `NumGears=3`, counting reverse. Copying the former into the latter would omit a ratio. The adapter verifies this convention instead of guessing.

Use `convert_car.py --electric-stock` with the ordinary build arguments to opt in. `--rigid-shell` adds experimental static exterior conversion. It does not install anything. The October 19 prototype has 686 own assets and passes the static package audit; its physics were staged separately into that package. A frozen EXE also successfully verified it through the installer backend.

Player confirmed both forward gears work in game. See [paint-group repairs](PAINT_GROUPS.md) for the next installed visual test.

Unfinished: wider shifting validation, AWD torque split and differential calibration, braking/regeneration behavior, source wheels/cabin, lamps and animation, paint groups, upgraded transmission policy and full source physics fidelity. Native Model S audio/media and some component behavior remain. The prototype was installed with verified backups into the existing C: modded test copy on October 19; gameplay testing is pending. The existing modded test copy was its build baseline; it cannot be installed into the clean B: copy without rebuilding and preparing that copy's reversible overlay.

This is a prototype and adapter foundation, not a claim of a completed playable e-tron conversion.
