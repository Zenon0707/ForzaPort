# FH2 shader contract research audit

Pinned unmodified MIT sources from conner-mcvay/fh2-mods FM5 importer v1.0.2 are retained with their license and hashes. Program.cs is ForzaPort's audit wrapper. It reads an existing FH2-format car archive and native FH2 materials/shaders, reports required vertex semantics, and writes candidate files to a fresh separate output directory. It does not install, run a game, or modify inputs. It explicitly rejects non-1.7 meshes; feed FH6 assets through ModelProbe first.

Run: `dotnet run --project research/fm5-reference -- CAR.zip OWN_MEDIA_NAME FH2_NATIVE_MEDIA_DIRECTORY FRESH_OUTPUT_DIRECTORY`.

A successful structural check does not certify runtime rendering. Shader inputs are a union of native shader variants. Position-only shadow draws may appear to miss colour-pass semantics; the report distinguishes them with visibleColourPass. Texture identity, animated transforms, motion/LOD selection, native stock/addon routes and source visual equivalence remain separate checks. Candidate conversions require unchanged index and position-buffer bytes. Do not install every changed file as a blanket fix.

The native Tesla control had 28 models, no changes and no missing inputs. Our Audi had 47 models, 19 candidate layout changes and 20 shadow-only warnings; no missing colour-pass semantics were found. This is not evidence that these layout changes fix the missing wheels.
