# 0.10.4 archive-only deployment evaluation

## User evidence

After the 0.10.3 routing correction, the user successfully started FH2 with the
new archives mounted. The Autoshow still displayed the fallback placeholder
vehicle. Startup acceptance is now established for that user test; converted
geometry acceptance is not. Do not conflate the two.

Read-only inspection of import receipt `incremental-1792667338526487000` and
the installed ZIP establishes a complete archive with 582 members, including
the owned carbin. ModelProbe parses its scene as ordinal 2502 and the correct
owned media identity. The desktop export contains the source carbin; the
installed scene was rebound by the normal recipient pass. It is not established
that exporting or saving the package caused the placeholder.

## Runtime representation problem

The installer deploys both a car ZIP and its entire loose staging tree. The
official runtime mounts loose folders at priorities above native archives.
The historical custom runtime additionally overrides the folder volume open
method (vtable +0x138): absolute `game:\media` paths are redirected through the
global filesystem opener. The official runtime does not contain this adapter.
File existence and carbin parsing therefore do not establish runtime file-open
compatibility of the duplicate loose representation. This is a concrete runtime
dependency difference, but no file-open trace was captured during the user's
placeholder run. Do not claim it is the conclusively isolated placeholder cause.

## Generic correction under test

`app/incremental_install.py::run` now deploys owned car contents only through
their finalized archive. Loose models, scenes, animations and textures remain in
the conversion package for diagnostics/rebinding, but are not also copied into
the runtime's higher-priority folder mount. Wheel ZIPs and shared resources retain
their existing paths. No custom runtime, car-specific mapping or geometry edits.

Before selecting this deployment representation, normal package validation must
prove exact archive/loose member-set and byte equality. The installer regenerates
the archive after recipient scene rebinding, then validates again. Nothing is
silently omitted from the packed representation. An old loose folder makes a
fresh import fail preflight; the tool never deletes an unowned folder. Old receipts
still undo all the files they previously wrote, including loose assets.

52 focused synthetic tests pass: registration, transaction/undo, locale routing,
manifest geometry, runtime setup, GUI flow, archive contents and export integrity.
The archive-route integration regression now also proves the installed own-car
loose directory is absent while staging is retained. No real conversion or
installation performed by the agent. B: remains unchanged.

## GUI acceptance

Open the 0.10.4 evaluation EXE. Undo the current import using receipt
`incremental-1792667338526487000/receipt.json`, then choose the same desktop
export ZIP and Add package to game. No reconversion required. Launch FH2 yourself
and inspect the imported Autoshow model. If a guard refuses, retain the evidence;
do not manually clear shared files. If the fallback persists, the next missing
evidence is a runtime trace of the requested carbin/model file-open path and
return value; offline parser success is insufficient.

Previous 0.10.2/0.10.3 applications, source snapshots and crash evidence remain
preserved. This checkpoint is local; no GitHub upload requested.
