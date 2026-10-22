# ForzaPort 0.10.13

Convert a Forza Horizon 6 car for Forza Horizon 2, then export it or add it to your game.

## Start here

1. Extract the whole ZIP. Do not run the app from inside the ZIP.
2. Open **ForzaPort.exe**.
3. Open **Settings**, choose your **FH2 / Azimuth folder**, then click **Check setup**.
4. If asked, allow **Prepare / update runtime**. Close FH2 first.
5. Open **Convert**, choose your source car ZIP, then click **Convert archive**.
6. When the build finishes, choose **Export ZIP** to save it, or **Add to game** to install it.
7. Start FH2 yourself and find the added car in the Autoshow.

Building a car does not install it. To install an already converted ZIP, choose that ZIP on the Convert page and click **Add package to game**.

## Folder layout

```text
ForzaPort0.10.13-Test/
  ForzaPort.exe
  README.txt
  Dependencies/
```

Keep the EXE and Dependencies folder together. Supplied resources are detected automatically. If a resource is missing, Settings explains what you need; individual paths are under **Advanced resource paths**.

## What you need

- Windows x64 and the supported **Azimuth 0.9.10** FH2 installation.
- **.NET 8 x64 Runtime** for the conversion helper. Python is included in the EXE.
- Your own FH6 car ZIP, readable source database, source Materials.zip and the matching conversion helper/native dependencies.
- Official Extra Options **0.2.98**, supplied in the dependency layout where included. The app can prepare it with backup and undo.

Game data and dependencies with unresolved redistribution rights are not supplied in the shareable tester ZIP. See `Dependencies/SETUP.txt`. An NDA does not replace dependency redistribution permission.

## Removing an import

Close FH2. Click **Undo / recover import** and choose the receipt created when you added that car. Keep the game's `_forzaport-backups` folder. If the app refuses because a shared file changed, stop and keep the error; do not delete files or replace the database manually.

## Current test status

A user has confirmed converted Autoshow geometry with 0.10.4 and a fresh source conversion reaching driving with 0.10.7. This is fixture evidence, not arbitrary-car compatibility or verification of every upgrade, material and animation.

The presentation evaluation update resolves names from source English localization and finds catalogue images automatically beside the original source game's car archive. Keep that game's `media/stripped` resources available. Missing images retain an explicitly reported donor fallback; explicit custom names remain supported. Existing converted ZIPs retain their original contents: reconvert the source to apply these changes.

The AO evaluation pass adapts unambiguous default source AO maps from BC7 alpha to native tiled R8 and binds them to converted stock/kit models. Thanks to Rock for the texture adapter. Supply the native Xbox One PC `xg.dll` in `Dependencies/TextureRuntime`; Azimuth's adapter is incompatible. Missing dependencies, conditional AO selectors and unavailable shared-library maps are reported. This is existing AO adaptation, not a new bake or a bent-normal shader port. Runtime appearance and UV sampling still need testing.

`pi-report.json` records source PI/class, translated target catalogue data and the unmeasured runtime PI separately. Category assignment uses localized source/native category hierarchies, never copied numeric IDs. Source English labels are discovered beside the source car archive, including when a custom vehicle name is used.

0.10.5 adds source-driven body-kit ownership and conditional part conversion for supported rigid layouts. Kit selection and driving require user testing. Use the matching helper in the supplied Dependencies folder; older helpers are rejected by setup.

This is an evaluation build. Materials, interiors, driver alignment, lights, animations, upgrades and physics can still need work. FH5 support is experimental. Whole-roster batch conversion is not release-ready.

## Source and credits

This repository contains the converter, GUI, tests and build scripts. Development-machine paths and historical investigation reports are kept locally rather than presented as user instructions. See [credits and dependency notices](CREDITS.md), [source navigation](docs/CODEBASE_MAP.md) and [build instructions](scripts/README.md).

Older downloads in GitHub Releases may predate this evaluation build; check the version before testing.

## 0.10.8 evaluation changes

Catalogue PI translation now preserves valid source display PI against native display bands instead of matching badge names. FH6's additional class no longer shifts that score into the wrong native badge. Native raw PI is interpolated: driving/owned PI is still calculated separately and unverified.

Donor selection ranks explicitly declared Mojo events/gauges against available native clips, and projector-side compatibility. Reports distinguish matched clip declarations from actual retargeting. Missing/conditional visible lamp channels, animation pivots and source clip conversion remain open. No speculative lamp-state remaps were added.

Undo-result receipts are explicitly refused with instructions to select a converted ZIP for reinstalling; they are not passed to legacy rollback. Existing backup and hash guards remain intact. AO remains awaiting user gameplay acceptance.

## 0.10.9 evaluation changes

New manufacturer registration uses the discovered source-game locale and logo archive root, independently of bundled Materials.zip placement. AO conversion supports BC7 alpha plus direct BC4/R8 scalar tiling without recompression. Recognized unsupported formats are reported per texture; malformed data still fails validation.

Vinyl mask conversion does not yet prove model UV sampling. Glass vinyl and dedicated source dirt mapping remain unsupported; conversion coverage reports dirt separately.

## 0.10.13 surface mapping evaluation

Source model conversion now restores source TEXCOORD0–4 and per-mesh UV transforms, including UV4 previously removed by the wire converter. Every referenced UV sample is checked again after serialization. Independent auxiliary-buffer copies protect position, index and normal data; conflicting/unrepresentable UV layouts fail explicitly.

The final scene pass restores supported source dirt/splatter participation on converted stock/kit models. The earlier scene reconstruction defaulted those fields to off. Native-only geometry and kit IDs are preserved. Source exclusions remain off; unknown masks are reported.

Reconvert original source ZIPs to apply these repairs. Test body vinyl orientation/seams, upgraded panels and off-road dirt buildup. Glass vinyl remains withheld and native dirt-shader appearance is an approximation; offline UV parity does not establish rendered fidelity.

## 0.10.13 backend compatibility evaluation

Missing source countries use the native foundation country field explicitly; the manufacturer remains the source manufacturer and diagnostics retain its true country. This is an approximation, not a country-resource port.

Unfamiliar positive piston counts can use a native engine with the same layout, aspiration and timing topology. Exact families take priority; otherwise closest cylinder count is ranked before body dimensions. Native cylinder identity and mechanical engine upgrade tiers remain approximations; source stock scalars and torque curves are adapted through existing checks. Rotor/piston, hybrid and incompatible engine topology are still refused. Audio uses a verified native bank.

GUI unchanged. Interior animation retargeting remains partial and is the next investigation. New fallbacks have synthetic regression coverage, not gameplay confirmation. Reconvert the original source ZIP to exercise them; old converted exports are unchanged.

## Driver pose consistency

The driver pass requires every native driver clip to retarget before replacing the pose set. Unsupported gearshift/gesture clips retain the entire native set, with explicit reporting. Publication failures restore original clips. Source hand IK, orientation retargeting and arbitrary cabin controllers remain unsupported.

0.10.13: neutral optional engine placeholders and same-level stock/optional tyre choices now adapt without guessing identities. Non-neutral unsupported components still fail. AO and native material finish approximations remain separate validation concerns.
