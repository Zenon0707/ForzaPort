# FH5 KITT first driving test

Installed as a separate **1982 Pontiac Firebird Trans Am K.I.T.T.** under the existing Pontiac manufacturer. Identity `ZZ_KITT_82`, car ID 3634. Original Pontiac and other imported cars remain registered. Rollback receipt: `ZZ_KITT_82-1792522224961620100`.

75 stock source model entries, including 22 cabin models, were assembled with supported original LOD/draw masks. 1,344,852 indexed rest positions match the source within 0.00001 m; measured maximum error was zero. Geometry is not merged or simplified. Selected skinned source parts used the explicit static rest-pose path with skin buffers removed, including header-count repair that avoids the previous exhaust loader problem.

Native Pontiac controller bones are placed at source pivots. Eight door/headlight clips and the four-track wiper clip have 12 typed constant-position keys retargeted; rotation and scale curves are unchanged. Fuel/speed/tach clips are byte-preserved because their bones were not targets. The native 49-bone skeleton reparses with maximum matrix error 3.7e-7. This is structural evidence, not proof of playback.

Source symbol and interior-LOD textures passed native tile/detile roundtrips. The FH5 thumbnail was found in RC35 and converted. A single source black factory choice resolves to FH2's verified native black finish. Donor-only visual upgrades are withheld rather than displayed as KITT parts.

## Explicit carryovers

Without a readable FH5 database, native 1987 Trans Am physics, mass (1,580 kg, front distribution 0.57), engine, audio, mechanical upgrades, wheels, brakes, collision, driver clips and cameras are retained. These are not claimed to be FH5 KITT data. The dashboard uses native controls and approximate surfaces; complete KITT displays, scanner sequencing and pursuit-mode geometry/animation are unfinished. Lamp masks/channels, popup travel, driver seating and cockpit LODs require visual feedback. No game was launched by the agent.

## First test

Find the new Pontiac and check loading, purchasing/driving, cockpit visibility, wheel/steering movement, pop-up headlights, doors in supported viewing modes, wipers, and lamp/brake/reverse behavior. Report visual errors before tuning source-specific effects. A driving-test package does not establish a completed conversion.

## Repeatable backend

`app/fh5_preview.py` builds this explicit donor-physics experiment in a fresh output directory. It converts source models, assembles the stock shell/cabin, stages typed native binds and animation positions, converts supported source textures and an explicitly supplied thumbnail, adapts the verified single factory finish, hides unconverted donor visual options, seals a package and proves every pre-existing database row remains. It never installs or launches. Required local ModelProbe, Granny and texture runtimes remain separately supplied. The public UI still treats FH5 building as experimental; this backend is not general FH5 parity.

179 regression tests, package validation and installed hashes passed. Original archives, game executables and saves were not modified. Only the C-drive test overlay was installed.
