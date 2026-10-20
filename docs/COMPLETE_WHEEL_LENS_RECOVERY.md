# Complete wheel and GR GT lens recovery

The user rejected the Audi morph-removal diagnostic: the rims became tiny inside the tyres. That isolated six-file patch was rolled back, preserving the lighting pass. Its package is marked runtime rejected. Removing wheel morphs is not a safe production fallback.

## Installed test

Thirteen payload files are installed across Audi and GR GT with separate guarded backups. The database, working reverse lights, physics and untargeted loose files are preserved; rebuilt car archives match the loose installation. No game was launched.

The wheels are rebuilt from complete converted source draw sets, including blur proxies. The new explicit `--wheel-finish-recovery SOURCE_MODEL COMPLETE_CONVERTED_MODEL NATIVE_TESLA_ZIP FRESH_OUTPUT` stage refuses incomplete mesh correspondence before creating output. It preserves source position/index streams, morph-buffer bytes and controller names. Native Tesla stock-wheel blur materials replace source blur shader approximations. Source wheel-paint base colours feed the native wheel-used painted-metal colour parameter, replacing generic steel; source multilayer flake/clearcoat remains approximated. Native cavity materials replace opaque plastic cavity approximations. This is an explicit diagnostic stage, not an automatic arbitrary-donor classifier.

All 82,767 Audi and 80,580 GR GT indexed corners match source positions with zero measured error. Reconstructed source normals match within half-precision tolerance: maximum component errors 0.000281 and 0.000322 respectively. These measurements do not identify a substantial normal corruption; source material translation and motion handling remain the test targets. All four changed model types have zero missing visible shader inputs. Shadow-only signature-union warnings are not proof of a colour-pass failure and their suggested layout changes were not installed.

The GR GT headlamp material 4 was still opaque despite using clear glass. Materials 4 and 5 now use the native GT86 transparent headlamp lens instance and draw flags. Existing emission channel 15 is unchanged. This is a lens-occlusion test, not a confirmed front-lamp fix or a new projected-beam implementation. Reverse materials are untouched.

## Retest and limits

Test stock wheels on both cars, stationary and moving, and GR GT front lamps in darkness. Check rim scale, finish and visibility. The full morph data is retained; width/profile upgrade behaviour still needs runtime verification. The source blur texture/finish is not reproduced exactly. The renderer may still require further motion-path translation. The game must remain closed during guarded rollback/install.

The Porsche was not changed in this pass. Its live scene already binds 25 source interior models, so missing cockpit content requires rendering/skinning/animation investigation rather than blindly copying another cabin. Its earlier calibration report includes 40 existing mechanical upgrade rows plus tyre processing; that is not a complete source-only upgrade menu. Interior fidelity, complete upgrades and animations remain open.
