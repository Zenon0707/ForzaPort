# New archive mount regression — 22 October 2026

## Evidence

The user's 0.10.2 GUI installed official Extra Options 0.2.98. B-drive
`winmm.dll` SHA-256 is `d372b3a331c93cbbbf984d9a3b5df63836fdfb2aee26a10660c838c4806ff3d5`.
The runtime receipt records the legacy-to-official replacement, and
`FH2_ExtraOptions.log` identifies 0.2.98 and successful loose-folder mounts.
The old INI header is a preserved comment, not the loaded DLL version.

Read-only analysis of `20261022T105231-565-35152.dmp` establishes:

- Exception at game RVA `0xfd1927`, null RCX dereference.
- Disassembly immediately before it reads manifest `Zip`, `path`, `dirstart`,
  `dirsize`, `direntries`, then calls the native file resolver at vtable +0x210.
- The resolver's output file pointer is null and is dereferenced unchecked.
- The path in the crash frame is the new wheel-library ZIP under virtual
  `game:\media\cars\_library\scene\wheels\...zip`.
- That file exists physically in native `media`, and its directory metadata
  matches the overlay manifest. Windows disk existence did not prove game
  resolver visibility. This failure occurs while mounting archives, before
  vehicle rendering; it is not evidence of a car model/material defect.

The official runtime's `features/media_overrides.c` mounts physical `mediapc`
at virtual `game:\media`, without hash-manifest filtering. The installer had
instead relocated new owned archives to physical native `media`. That mapping
was inherited from the manifest experiment and was mistakenly described as
test-proven despite having no successful gameplay acceptance.

## Generic correction

`app/zip_manifest.py::install_path` now keeps new car and wheel-library ZIPs
under physical `mediapc`. `virtual_path` maps that backing path to virtual
`game:\media`, retaining the native scene/manifest identity. Shared native
locales retain the existing guarded dual-copy/manifest transaction. No model,
database translation, source archive, native runtime or car-specific rule changes.
Old receipts still retain their own physical destinations for guarded undo.

This corrects the identified routing mismatch. The precise reason the native
volume rejects the new native-media file is not independently traced through
the entire native resolver. Runtime success with the corrected loose path
requires the user's next GUI install and game launch; do not claim it passed.

## Validation and test handoff

42 targeted synthetic tests pass: ZIP manifests, incremental registration/undo,
locale ownership/routing, runtime preparation and GUI flow. New tests check
that both owned archive paths resolve through the official loose mount and
that their manifest spans match installed bytes, then exercise guarded undo.
No real conversion, installation, game launch or B-drive write was performed
while diagnosing or implementing this correction.

The user should Undo the current import through the new GUI using its receipt
`incremental-1792666331035564800/receipt.json`, then Add the existing staged
package again. Re-conversion is unnecessary for an installer path correction.
Keep all receipts/backups and do not undo the working official runtime.
If any ownership guard refuses, stop rather than overwriting shared files.

Private output: workspace `outputs/day82-runtime-crash`; includes bounded
dump evidence, source-before copies, targeted log and rebuilt App. No GitHub
upload is requested. 0.10.2 and prior evidence remain preserved.
