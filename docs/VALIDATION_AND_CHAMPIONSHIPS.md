Source checkout: run the examples below from the `app/` folder.

# Automated validation and championship investigation

## Repeatable validation

Run `python validate_all.py --output validation.json` from the converter source folder. Add `--package PATH` for each generated package to audit. The command exits nonzero on regression or package failure, preserves the complete test log, and emits a JSON report. Reports must remain outside audited packages. Tests use an isolated temporary directory beside the report; no game launch or installation occurs.

The October 19 run passed **57 tests and the real integrated Yaris smoke package** (405 own assets, 412 payload files). This validates supported static contracts, not driving, graphics, sound, save compatibility or anti-lag behavior. Four new regression cases cover the championship inventory's media matching, coincident-ID rejection, ambiguous-media rejection and orphan reporting.

## Actual championship data path

FH2 database joins:

`Data_Car.Id -> Data_Car_Buckets.CarId -> CarBuckets.Id`

`Campaigns.CarBucket -> CarBuckets.Id`

`AnthemEvents.CampaignId -> Campaigns.Id`

`AnthemEventRaces.AnthemEventId -> AnthemEvents.AnthemEventId`

`CarClasses` is separate: it defines performance-class thresholds and badges. `List_CarType` has only three entries in both inspected databases; it is not the detailed championship category list. `EventRestrictions` is empty in this native FH2 database, so inserting restrictions there is not an evidenced route to career eligibility.

Native FH2 has **38 bucket definitions and 198 campaigns covering 28 distinct buckets**. Six base road-trip locations each have 28 campaigns; the island location has 30. This is an observed arrangement, not proof that the menu accepts arbitrary additional entries. FH6 has **49 bucket definitions**, including ten parent groups and empty categories. The difference of eleven definitions must not be described as eleven ready-to-add championships.

Both games retain `CarBuckets` and `Data_Car_Buckets`, but numeric IDs and parent IDs are not portable. Example: FH6 bucket 40 shares two native media identities with FH2 bucket 38; FH6 bucket 42 shares nine with FH2 bucket 21. Several source categories split across native categories, so automatic majority mapping would lose meaning. The audit deliberately produces candidates, not approved mappings.

Yaris source ordinal 3629 belongs to bucket **35**. The native bucket has eight linked campaigns. Importing its explicit bucket membership is preferable to inheriting a donor's category, subject to reviewing the localized category name and confirming eligibility in game.

## New categories: practical implementation sequence

1. Resolve FH6 category localization and inventory imported cars per category. Keep the original name token and source bucket ID as provenance. The current audit cannot decode those tokens and uses example media names instead.
2. Review explicit source-to-native category mappings. Reuse an existing category when appropriate; allocate collision-free new bucket IDs when a genuinely new category is wanted. Never copy the source parent numbers directly.
3. Build an offline patch planner for one new category at one existing base-game location. Clone an ordinary native campaign and its linked event/race rows using fresh IDs; preserve native track, race mode and weather references. Add car membership and native localization. Keep new artwork optional until its lookup is understood.
4. Validate every link, localization reference, route, duplicate ID and participant pool. Insufficient eligible AI cars needs an explicit policy; user confirmation that the Yaris can be driven by AI does not establish every new category will populate a full grid.
5. Test menu discovery, entry eligibility, race completion, standings, championship count and road-trip progression on a disposable save. `AnthemEventUnlocks.ChampionshipCount`, `AnthemEventLimits`, and career championship-history/standings tables demonstrate progression coupling. Do not edit existing saves or global completion requirements speculatively.
6. Only after that proof, make campaign/category expansion an optional converter feature with its own reversible installation manifest. Map new-car membership separately from expanding the career.

There is no evidence yet that adding database rows alone supplies a championship tile or bypasses any executable limits. New category artwork, UI enumeration and persistent progress remain unresolved. No live championship rows, saves or game assets were changed by this investigation.

## Reproduce the category audit

`python championship_audit.py --source-db FH6.sqlite --native-db FH2.slt --output category-audit.json`

Both databases open read-only. The audit verifies their hashes did not change during the run. The JSON lists every source bucket, sample cars, shared-media mapping votes, native campaign/event/race counts, orphan membership references and both games' performance-class definitions. Identical car ordinals alone never count as mapping evidence. Candidate counts include every database car, not a guarantee of installed/drivable content.
