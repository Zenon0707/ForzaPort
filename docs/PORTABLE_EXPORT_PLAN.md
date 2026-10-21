# Incremental export implementation

New builds now export database-free registration deltas and use recipient-side registration. See [INCREMENTAL_IMPORT](INCREMENTAL_IMPORT.md) for actual behaviour, guarded undo and validation limits. Legacy snapshot exports are refused; rebuild them. Redistribution rights and separately supplied runtime dependencies remain unresolved public-release work.

## Historical requirements (superseded status)

# Portable export requirements

Current exported car packages contain a database built against one installation and require that exact baseline. They are private development artifacts, not general Discord installers.

A portable format must carry versioned source provenance, converted assets and declarative vehicle/upgrade/string/thumbnail operations instead of the sender's database. On the recipient it must validate the game/version and native donor resources, allocate unused car/component/string/upgrade IDs, rebase every dependent reference, compose registration against the recipient's current database, verify unrelated rows remain unchanged, then use the existing closed-game/hash/backup/receipt install and undo safeguards. Saves must not be edited. Repeated installs and existing source identities need explicit collision policy.

Packaging also needs a dependency/asset redistribution inventory and clean-machine tests. This is planned work; the current Export package ZIP button does not implement it. Screenshots, gameplay and a technical summary remain the practical public demonstration.
