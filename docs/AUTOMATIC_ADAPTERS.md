# Automatic adaptation and visual test pass

The converter now offers opt-in `--auto-stock` and `--auto-lights`. These are staged features, not a claim of universal source physics support.

Stock adaptation copies source dimensions, wheelbase, tracks, ride-height bounds, mass, tyre dimensions and stock gearing onto isolated target owners. Electric cars use the motor adapter. Combustion cars require compatible cylinder/configuration/aspiration/timing topology; unsupported hybrids and ambiguous upgrade ownership fail closed. Native upgraded tiers are not recalibrated. Articulation, animation rigs and suspension behaviour still require gameplay validation. Incomplete automatic builds cannot be installed.

`approximate_audio.py` separately recommends native combustion sounds without decrypting, uploading or installing banks. It does not verify bank availability or audible quality.

## Installed visual test

On 19 October the C-drive test copy received only own-car visual updates, through the receipt-based installer. The database and powertrain were unchanged. B-drive stock was untouched.

Yaris projector RGB fields 2 and 17 were adapted from native Corrado (1, 0.8, 0.6) to source Yaris (0.7, 0.8, 1). Projector positions, textures and intensities remain native. The bounded LDFB parser supports versions 1 and 3 and rejects ambiguous source colours. Tesla projector fields do not match this adapter and are explicitly unsupported.

E-tron windows use the proven native clear-glass approximation at opacity 0.22. Supported lamp states map to native materials; rear coloured lenses receive approximate red, not exact source texture reconstruction. Unknown states remain unchanged and are reported. Material edits preserve vertex/index buffers. Test glass, tail/brake lights and white reverse lights in game before calling the result complete.

## Skinning

The Audi steering wheel and GR GT exhaust contain skinning buffers. The current rigid converter correctly withholds these meshes. A skinning audit now exports layout, influence-buffer and bone information for future support. There is no weight-removal workaround or claim of full animated skinning support.

Validation: 92 automated tests passed. Gameplay validation of this visual pass remains pending. Stock geometry/powertrain changes remain offline and were not installed.

Later research adds an explicit guarded [static rest-pose preview](SKIN_BINDPOSE.md). Animated skinning remains unsupported; the default rigid path still rejects it.
