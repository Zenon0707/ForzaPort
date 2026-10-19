# Required stock physics mass and centre of mass

This is a required step for every full source-shell conversion (`--rigid-shell`), independently of `--auto-stock` engine/transmission calibration. First-piece model probes and `--baseline-only` diagnostics deliberately retain their donor baseline. `geometry_adapter.adapt_car` stages this step on isolated own-car body rows; incomplete/missing/ambiguous mass data blocks a complete conversion.

## Resolve ownership before copying

Find exactly one source and target stock List_UpgradeCarBody row via Ordinal and IsStock, then resolve each CarBodyID. Refuse a target body shared by other cars. Resolve exactly one stock List_UpgradeCarBodyWeight row under each body. Preserve target car/body/part IDs, stock flags, menu levels, prices and unrelated rows.

| Source field | Target field | Purpose |
| --- | --- | --- |
| Data_Car.CurbWeight | same | Display/catalogue mass (the tested databases store hundreds of kg) |
| Data_Car.WeightDistribution | same | Catalogue front fraction |
| List_UpgradeCarBodyWeight.Mass, InitialMass | same | Stock physics mass, kg |
| CMHeight | same | Stock centre-of-mass height |
| CMBackFront, CMLeftRight | same | Fore/aft and lateral centre-of-mass fractions |
| BlockDimX/Y/Z | same | Stock inertia block dimensions |
| Data_CarBody dimensions, model wheelbase/tracks/ride heights/bounds | common native fields | Source stock geometry endpoints |

Copy finite values only, enforce plausible ranges and preserve all native identities. Read values back and compare against the source. CurbWeight alone is not a physics mass conversion. Tested endpoints: GT3 RS 1450 kg/0.39 front; e-tron 2347 kg/0.50; GR GT 1725 kg/0.45.

Native stock geometry overrides are replaced with source CarTrackOffsets (explicit zeros when absent); separate source spacer upgrade tiers are only reported. Complete skeleton/contact adaptation is separate.

Engine mass is copied when compatible source stock powertrain calibration is applied. This is not a claim of exact effective mass/balance for saved tunes, swapped engines or every upgrade. Native upgraded weight stages and component MassDiff/WeightDistDiff policies still need their own adapter; do not claim full source upgrade parity from stock endpoints.

Every new full vehicle must pass isolation, stock ownership, finite-value, source endpoint and SQLite checks. No live writes occur during conversion. The installer retains stale-input checks, verified backups and receipt-based undo.
