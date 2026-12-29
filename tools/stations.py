# SPDX-License-Identifier: MIT
"""Inspect named Blender cameras or render their views, without editing the file."""
import argparse
import os
from pathlib import Path
import sys
import bpy


def main():
    scene = bpy.context.scene
    if not bpy.app.background or not scene.get("项目"):
        raise RuntimeError("Open the generated campus in a separate background process.")
    cams = {ob["shot"]: ob for ob in scene.objects if ob.type == "CAMERA" and "shot" in ob}
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--shots", nargs="+", choices=sorted(cams), help="Omit to list all cameras")
    options.add_argument("--out", type=Path, default=Path("build/stills"))
    options.add_argument("--width", type=int, default=1920)
    options.add_argument("--samples", type=int, default=12)
    options.add_argument("--frame", type=int, default=73)
    args = options.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not args.shots:
        for key, ob in sorted(cams.items(), key=lambda item: item[1].name):
            print(f"{ob.name}  {key:12}  {tuple(round(x, 2) for x in ob.matrix_world.translation)}")
        return
    if args.width < 32 or args.width % 16 or args.samples < 1:
        options.error("Use a width divisible by 16 and a positive sample count.")
    if not scene.frame_start <= args.frame <= scene.frame_end:
        options.error(f"Choose a frame in {scene.frame_start}..{scene.frame_end}.")
    if len(set(args.shots)) != len(args.shots):
        options.error("Please use each shot only once.")
    root = args.out.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    dest = {key: root / (key + ".jpg") for key in args.shots}
    for file in dest.values():
        if file.exists():
            raise FileExistsError(file)
    if "BLENDER_TEMP" in os.environ:
        bpy.context.preferences.filepaths.temporary_directory = os.environ["BLENDER_TEMP"]
    scene.frame_set(args.frame)
    r = scene.render
    r.resolution_x = args.width
    r.resolution_y = args.width * 9 // 16
    r.resolution_percentage = 100
    r.use_persistent_data = True
    r.use_motion_blur = False
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 96
    c = scene.cycles
    c.samples = args.samples
    c.use_adaptive_sampling = False
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.max_bounces = 3
    c.caustics_reflective = c.caustics_refractive = False
    for key, file in dest.items():
        scene.camera = cams[key]
        r.filepath = str(file)
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(key)
        print(f"Rendered {cams[key].name} → {file}", flush=True)


if __name__ == "__main__":
    main()
