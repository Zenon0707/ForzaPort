# ForzaPort 0.10.14

Windows evaluation converter for user-owned FH6 vehicle assets into FH2/Azimuth packages. Building and installing are separate operations. Arbitrary-car compatibility and complete interior animations are not guaranteed.

## Start here

1. Keep **ForzaPort.exe** beside its **Dependencies** folder. Double-click the EXE.
2. In Settings, choose your FH2/Azimuth folder. Prepared dependencies beside the EXE are detected automatically.
3. Click **Check setup**. Use **Prepare / update runtime** if requested.
4. On Convert, choose an original source car ZIP and click **Convert archive**. This builds a package; it does not install it.
5. Review the report. Choose **Add to game** to install, or **Export ZIP** to save the converted package. Close FH2 before installing or undoing.

An already-converted ZIP can be selected and added directly. It does not gain new conversion fixes merely by installing it with a newer app; reconvert the original source for those fixes.

```text
ForzaPort/
  ForzaPort.exe
  README.txt
  Dependencies/
```

## Remove an import

Click **Undo / recover import**. Select the vehicle marked **Installed - available to undo**, using its operation number and date/time. Completed Undo records and already-removed imports are history only. Interrupted operations offer recovery.

The confirmation about saved-car dependencies still applies. Saves are never edited. Changed or dependent records can block Undo; do not delete receipts or overwrite the database to bypass a guard.

## Required resources

The tested setup is Azimuth 0.9.10 with official Extra Options 0.2.98. Microsoft .NET 8 x64 Runtime is external; Python is included. Conversion also requires the matching prepared ModelProbe helper, texture libraries, readable source database and source materials. Check setup explains missing requirements. See Dependencies/SETUP.txt.

Game data and vendor libraries without redistribution clearance must be supplied separately. An owner-populated dependency folder is private, not a cleared public distribution.

## Current limits

- Source geometry, textures, wheels and supported attachments are converted through generic passes; structural validation is separate from gameplay acceptance.
- Source colours use glossy native solid paint by default. Source special finishes, material appearance and AO rendering still need testing.
- Unsupported engine/country data uses explicit native approximations where supported. Stock tyre selection uses exact part identity, including stock slick/off-road choices.
- Driver translation requires a consistent complete native pose set. Hand IK, arbitrary cabin controllers, digital screens and dial animation mapping remain incomplete.
- New builds report source/native instrument declarations and candidate models. Name matches are not claimed as working telemetry bindings.

Source and tests: this repository. Maintainer entry point: docs/CODEBASE_MAP.md. Windows build instructions: scripts/README.md.
