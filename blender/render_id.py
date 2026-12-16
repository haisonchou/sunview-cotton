"""Render an object-ID image from a sun direction, with Cycles, for E5.

Why: the paper's dose comes from a z-buffer rasteriser.  For E5 we need the
*same geometric quantity* -- the projected area of every organ that the beam
reaches -- computed by an independent ray tracer.  Cycles' visibility is that
reference: one sample, no bounces, no AA, and every organ painted with its index
encoded in RGB.

    blender -b -P blender/render_id.py -- --scene out/scene_base --out out/id \
            --sun 69 --azimuth 135 --res 512 --extent 1.6

Output: `id_s<sun>_a<az>.png` (RGBA, index = 256*R + G) and a one-line JSON
sidecar with the framing, so the Python side can convert pixels to m2.

Colour management is forced to Raw: otherwise the sRGB transfer function bends
the index codes and the decode silently drifts by one.
"""

import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sun", type=float, required=True)
    ap.add_argument("--azimuth", type=float, required=True)
    ap.add_argument("--res", type=int, default=512)
    ap.add_argument("--extent", type=float, default=1.6, help="ortho width, metres")
    ap.add_argument("--centre-z", type=float, default=None)
    return ap.parse_args(argv)


def index_colour(i: int):
    """8-bit-safe encoding: i = 256*R + G (0 <= i < 65536)."""
    return ((i // 256) / 255.0, (i % 256) / 255.0, 0.0, 1.0)


def main():
    args = parse_args()
    args.scene = os.path.abspath(args.scene)
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    bpy.ops.wm.obj_import(filepath=os.path.join(args.scene, "scene.obj"),
                          forward_axis="Y", up_axis="Z")
    meta = json.load(open(os.path.join(args.scene, "organs.json")))
    organs = meta["organs"]
    n = len(organs)
    if n >= 65536:
        raise SystemExit("too many organs for the 16-bit index")

    mat = bpy.data.materials.new("id")
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        nt.nodes.remove(node)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    for ob in bpy.data.objects:
        if not ob.name.startswith("organ_"):
            continue
        idx = int(ob.name.split("_")[1])
        if idx >= n:
            continue
        ob.data.materials.clear()
        # per-object material so the colour can differ per organ
        m = mat.copy()
        m.node_tree.nodes["Emission"].inputs["Color"].default_value = index_colour(idx)
        ob.data.materials.append(m)

    # ortho camera looking from the sun
    e, a = math.radians(args.sun), math.radians(args.azimuth)
    direction = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    height = meta.get("height", 0.8)
    centre = Vector((0.0, 0.0, args.centre_z if args.centre_z is not None else height * 0.5))
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = args.extent
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = centre + 10.0 * direction
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (-direction).to_track_quat("-Z", "Y")
    bpy.context.scene.camera = cam

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.render.resolution_x = args.res
    sc.render.resolution_y = args.res
    sc.render.resolution_percentage = 100
    sc.render.filter_size = 0.0
    sc.render.dither_intensity = 0.0   # dither adds +-1/255 and corrupts the index
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.color_management = "OVERRIDE"
    sc.render.image_settings.view_settings.view_transform = "Raw"
    sc.render.image_settings.view_settings.look = "None"
    sc.render.image_settings.view_settings.exposure = 0.0
    sc.render.image_settings.view_settings.gamma = 1.0

    tag = f"id_s{args.sun:04.1f}_a{args.azimuth:05.1f}"
    sc.render.filepath = os.path.join(args.out, tag + ".png")
    bpy.ops.render.render(write_still=True)

    sidecar = dict(sun=args.sun, azimuth=args.azimuth, res=args.res,
                   extent_m=args.extent, centre_z=float(centre.z),
                   encoding="index = 256*R + G", n_organs=n,
                   file=os.path.basename(sc.render.filepath))
    with open(os.path.join(args.out, tag + ".json"), "w", encoding="utf-8") as fh:
        json.dump(sidecar, fh, indent=1)
    print(f"[id] {sc.render.filepath}  ({n} organs, extent {args.extent} m)")


if __name__ == "__main__":
    main()
