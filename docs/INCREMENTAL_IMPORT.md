# Incremental car registration and installation

The normal FH6 build and experimental FH5 preview now seal `incremental-car-v1` packages. They carry converted assets, `registration-delta.json`, provenance, native dependencies, coverage and integrity manifests. The completed converter still uses an isolated temporary database to run its existing adapters; sealing extracts only additive rows/string operations and removes that database from the payload. New exports refuse legacy snapshot packages.

## Recipient workflow

Build a car, then **Add Car**, or use **Add package ZIP** without building locally. Both enter the same recipient registration engine. The prepared matching ModelProbe helper remains required for scene-ID binding. Building does not install. Another user's game assets and conversion prerequisites are not bundled in the app.

`registration_delta.seal` refuses changed/removed pre-existing rows. `apply_database` checks the exact SQL schema, allocates owned table namespaces, resolves shared manufacturer codes, validates native row dependencies and remaps explicit FH2 relationships plus declared foreign keys. Car, owner, component, wheel, curve, physics and upgrade identities are allocated independently. Repeated CarPartPositions identifiers are a nonunique native group, preserved as a multiset rather than guessed to be SQL primary keys.

`incremental_install.prepare` merges new strings into current EN/GB tables, resolves hash collisions, remaps database tokens, rewrites scene ordinal/conditional part/body IDs through the existing scene serializer, renames thumbnails and regenerates the owned archives. It reuses package/geometry/ownership and conversion-contract validation after rebinding. Source build IDs remain provenance; allocated recipient IDs appear in the receipt.

The game-closed check and target-wide lock remain mandatory for mutation. Current DB/locales/history are rechecked after staging. The operation backs up every changed destination and journals database, assets, locales and import history together. Each file replacement is atomic; the group is not a filesystem transaction. A caught failure restores prior files; an interrupted journal blocks further operations until guarded recovery. `install_package recover --test-root ... --receipt ...` restores only destinations still matching before/after hashes. Undo's receipt picker also recognises interrupted operations.

## Repeated use and undo

The current recipient database is authoritative on every Add Car; previous imports and unrelated mods are preserved. A source identity already in incremental or legacy import history is refused. Updating an existing import is not yet implemented. Existing media/asset collisions are refused rather than renamed invisibly.

**Undo Car Import** deletes only rows and assets recorded for that import, and removes owned localization entries while preserving later additions. It checks current row/asset values and scans declared/explicit incoming relationships. Later mods/imports referencing an owned record block removal, including a shared make first created by that import. It never restores an old whole database over later imports. Original native game databases, all prior receipts and backups remain intact.

FH2 saves are opaque to this engine. Removal requires explicit confirmation that the car is not owned or referenced by a save/tune/other mod; otherwise it is refused. This confirmation does not claim automatic save safety. No save reads/writes or game launch occur.

## Validation and limits

Targeted tests cover independent namespace allocation, three imports then middle undo and a fourth import, unrelated modifications, shared makes, duplicate rejection, rollback, tampering and schema refusal. Real converted GR GT/Porsche/Audi packages are exercised against an isolated native target; local evidence is under `outputs/day76-incremental`. Offline coexistence is not user-confirmed Autoshow or driving success.

Known compatibility remains bounded by the supported FH2 schema, native resources and conversion passes. Schema changes fail closed. Legacy repair packages retain their exact-baseline installer path; they are not silently migrated. Roster conversion still needs scheduling/UX work, but independent incremental packages can be installed successively without manual database composition. Redistribution rights and clean-machine dependency packaging remain separate release requirements.

Checkpoint evidence: 63 targeted tests passed. Three existing converted packages (GR GT/Porsche/Audi) were sealed and installed successively into `outputs/day76-incremental/recipient`. The middle Porsche import was removed; complete table multiset comparison showed only its recorded rows removed, with GR GT/Audi retained. A fresh normal Honda conversion completed, exported a database-free ZIP, and installed as the fourth vehicle after middle undo; GR GT/Audi/Honda coexist at IDs 3630/3632/3633. All original rows across 288 native tables were preserved. The fourth-import scenario also passes the synthetic regression. This did not rebuild the source cars or validate driving. A harness-held SQLite reader initially blocked the isolated undo; the journal recovery path restored the interrupted state, and the corrected closed-reader run passed.

Recovery explicitly checks whether an abandoned installer PID has exited before clearing a stale lock. Live/unknown locks remain protected. Database/locales/history snapshots include both native and overlay destinations so an overlay appearing during staging cannot be overwritten. Undo also refuses database references to owned localization or asset paths.

The final targeted incremental module has 15 passing regressions, including import again after undo. Empty owned directories are pruned so they cannot become false asset collisions; rollback restores any pruned parent directories before copying backups.
