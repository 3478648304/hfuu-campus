# HFUU Campus

[简体中文](../README.md) · [Camera list](film.md) · [Reconstruction notes](reconstruction.md)

![The gate at No. 158, Jinxiu Avenue](img/south.jpg)

This is an independent Blender reconstruction of Hefei University on both sides of Jinxiu Avenue. It includes the teaching blocks, pedestrian bridges, library, sports areas, landscaped streets and the swimming hall. The cat, squirrel, birds, butterflies and passing students have local animation tracks.

## Quick start

Download the full repository. Extract it before building. The project was tested with Blender 5.3.1 and its bundled NumPy. No add-ons, remote map services or image textures are required.

Windows users can double-click `build.cmd`. It checks the source data, builds one scene and reopens it for validation. If the destination file already exists, the script checks it without overwriting it. Optional environment variables `HFUU_BLENDER` and `HFUU_BUILD_DIR` override the executable and build directory.

From the repository root on any OS, with Blender on your path, run the following commands.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P src/build.py -- --out build/HFUU-Campus.blend
blender -b --factory-startup --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/verify_scene.py
```

Use `--light` on the build command to omit the finest fur. Use a fresh path to avoid conflicts. The script runs only in a background process. The project stores compact source arrays, so the full Blender file is generated locally.

Open `build/HFUU-Campus.blend`. In collection 91, select camera 25 for the site plan, 07 for the pool, 09 for the cat, 31 for the squirrel, or 35–37 for the lettering on the gates and the swimming hall. With the pointer in the 3D viewport, press Ctrl + Numpad 0 and then F12. The scene timeline contains 144 frames at 24 fps. Open `docs/index.html` locally to follow a 100-second single-take aerial tour at 60 fps or browse 24 shots in the 64-second edit. Selecting a local copy of either film synchronises the map with playback. The page keeps the video in the current tab. The repository contains stills and code. Both movie files are kept out of version control.

To preview the aerial path, run `blender --disable-autoexec build/HFUU-Campus.blend --python-exit-code 1 -P tools/flight_camera.py`. The script adds a baked 6,000-frame camera in memory. Close without saving to keep the original timeline. The [flight workflow](film.md#复现航拍版) uses a separate OpenGL pass with simplified vegetation, shadows and materials. This virtual camera path is for the model only.

## Accuracy and licence

Model units are metres. Coordinates are relative, with east on +X and north on +Y. Important facades and locations were checked visually against site photographs, a short walkthrough and published campus diagrams. Unseen sides, dimensions, interior details, movements and surrounding blocks are approximate. Do not use this model for surveying or navigation.

The code and written documentation use the [MIT licence](../LICENSE). Original models, motion data and renders use [CC BY 4.0](../LICENSES/CC-BY-4.0.md). Credit [HFUU Campus Contributors](https://github.com/3478648304/hfuu-campus), link to the [licence](https://creativecommons.org/licenses/by/4.0/) and indicate changes. These licences cover the contributors’ own work. Rights in the university name, marks and original calligraphy remain with their respective holders.
