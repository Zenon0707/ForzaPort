# 0.10.14 evaluation checkpoint

Undo now lists installed cars and history with operation numbers, local timestamps and readable status. Existing receipts are not renamed or rewritten; active eligibility is checked against the registry. New receipts record creation time, operation number and vehicle display name. Original backend guards and saved-car confirmation remain.

31 focused regressions cover receipt history, isolated Add Car/Undo, explicit source tyre identity and instrument declaration analysis. The instrument pass is read-only analysis in the normal build; it does not map runtime screen telemetry or needle animation. Glossy native solid paint remains the default source-colour approximation.

Build with scripts/build_windows.py and package with scripts/package_portable.py. Prepared external dependencies are required. Owner-populated resources are not publicly cleared.

No live game, installed car, save or rollback receipt was changed during this development pass. Real fresh conversion and gameplay remain user tests.
