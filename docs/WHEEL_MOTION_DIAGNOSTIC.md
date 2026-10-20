# Audi static stock-wheel motion diagnostic

**Runtime rejected and rolled back:** the user observed severely undersized rims inside the tyres. Retaining the named channels did not preserve the expected wheel dimensions once per-draw morphs were removed. Do not reinstall this diagnostic. The next test restores complete morph/blur geometry; see [complete wheel and lens recovery](COMPLETE_WHEEL_LENS_RECOVERY.md).

The user still reports disappearing Audi wheels while moving after the LOD fallback. Lighting feedback changes were installed first, with separate receipts. The game was not opened by the agent.

## Read-only findings

The active Audi wheel has 33 retained draws, no remaining blur/proxy draws, and three morph buffers. Every retained draw still has two morph targets. Source and native Tesla wheels both have `weight[0]` and `weight[1]` controller names. The source has 51 draws, including the omitted 18 blur/proxy draws; the native Tesla has 49. The active model header already permits all seven LOD flags (127). Extending mesh LOD coverage did not remove the retained morph state.

Source and active Audi morph-buffer data hashes match. Source MBuf minor version is 1.1; native Tesla uses 1.0. This difference is recorded, but is not proof that the data is incompatible. All inspected draw SourceMeshIndex values are zero in source, active and native controls. No vertices or bind matrices were changed based on unreferenced bones.

Retaining motion/morph state while withholding the corresponding blur/proxy geometry is a testable visibility hypothesis. The actual runtime weights and selected rendering path have not been captured, and no evaluated morph collapse is claimed.

## Installed isolated diagnostic

The explicit `--stage-wheel-rest-pose INPUT FRESH_OUTPUT` command detaches all 33 rigid draws from morph buffers (`MorphTargetCount=0`, buffer index -1), removes the three MBuf blobs and updates the model's buffer inventory from eight to five. It retains the two named controller channels to preserve the stock-wheel controller lookup and retains existing LOD coverage. Native rigid exhaust controls establish that zero morph targets is a valid mesh encoding; they do not prove stock-wheel runtime behavior.

Position/index buffer bytes and all 33 draw bounds, counts, bones, material paths and LOD/render flags are unchanged. The result passes the new header-count guards. Four wheel aliases, the car archive and wheel-library archive were updated from the current installation, preserving the newly installed lamps and glass. The six-file wheel change has its own guarded rollback receipt.

This is a stock-wheel diagnostic, not a production source wheel solution. Motion blur and morph-driven width/profile adjustments are disabled. Native/controller animation and rendering still require user confirmation. Test stock wheel visibility stopped and moving before treating it as an improvement. Wheel materials/AO appearance is a separate outstanding issue.
