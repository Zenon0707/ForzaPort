A standalone Windows EXE is now available from GitHub Releases. The Python launcher below remains available for developers.

# ForzaPort desktop preview

Start `Launch_ForzaPort.cmd` on Windows with Python installed. The interface is an early functional workshop, not a finished whole-roster converter.

Choose your FH2 folder (the outer folder or its `azimuth-windows` child) and decrypted FH6 database, scan cars, select entries, and preview/export a roster plan. The source inventory currently includes all database rows; availability, source archives and conversion readiness are not implied by appearing in the list. Names shown are stable media identities until localized display-name support is added.

- Add alongside FH2 plans separate identities, including when the source has a matching native car.
- Merge plans matching identities for replacement; ambiguous matches are blocked. Matching currently uses MediaName ignoring case, not guesses about model names.
- Replace plans hiding the native visible roster while preserving assets required as dependencies. It does not delete game files.

All three modes are planning-only. Bulk conversion, roster hiding and merge installation are unfinished. The existing sealed single-car package installer remains separate, with Verify, Install and Undo controls. Builds must target the current installation database; a package made for another modded copy will be refused.

The supplied B: stock installation was detected with 354 database cars and no `mediapc` overlay. Source FH6 inventory contains 682 rows. A reversible overlay bootstrap is required before single-car packages can be built/installed there. The interface reports this blocker instead of silently seeding or overwriting native files.

## Undo guarantees and current evidence

Installation writes a receipt under `_forzaport-backups`, backs up overwritten bytes and verifies backup hashes before modifying payload files. Undo checks installed-file hashes and backup hashes before restoring. Changes made after installation block undo; undo installations in reverse order. Backups must remain available. Import-history metadata is now backed up/restored too; older receipts without that metadata retain their old behavior.

Local validation covers install/undo/reinstall, failed-copy restoration, altered destination refusal, altered backup refusal, target locking and import-history restoration/conflicts. Twenty-six isolated installer tests also passed inside a temporary folder on the supplied B: drive, and that test folder was removed. These used synthetic fixtures, not a real car installation. No stock game assets or saves were modified. Desktop creation and a real database scan were smoke-tested, not a full interactive visual inspection.

This is not yet a power-loss recovery system. Receipts/backups survive for diagnosis, but interrupted installation recovery needs a dedicated resume workflow. Game folders, package files and receipts must be trusted local inputs.
