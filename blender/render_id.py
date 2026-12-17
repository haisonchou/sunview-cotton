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
import time

import bpy
from mathutils import Matrix, Vector


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sun", type=float, default=None,
                    help="single solar elevation (degrees); ignored when --suns is given")
    ap.add_argument("--suns", default=None,
                    help="comma-separated solar elevations for one-process batch rendering")
    ap.add_argument("--poses", default=None,
                    help="comma-separated elev:az pairs for a full sun path; overrides --sun/--suns")
    ap.add_argument("--azimuth", type=float, default=None,
                    help="fixed azimuth for --sun/--suns")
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

    # ortho camera looking from the sun; the camera is reused for a batch
    height = meta.get("height", 0.8)
    centre = Vector((0.0, 0.0, args.centre_z if args.centre_z is not None else height * 0.5))
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = args.extent
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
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

    if args.poses:
        pairs = []
        for item in args.poses.split(","):
            elev, az = item.split(":")
            pairs.append((float(elev), float(az)))
    elif args.suns:
        if args.azimuth is None:
            raise SystemExit("--suns needs --azimuth")
        pairs = [(float(x), float(args.azimuth))
                 for x in args.suns.split(",") if x.strip()]
    elif args.sun is not None:
        if args.azimuth is None:
            raise SystemExit("--sun needs --azimuth")
        pairs = [(float(args.sun), float(args.azimuth))]
    else:
        raise SystemExit("give --sun, --suns or --poses")

    batch_t0 = time.perf_counter()
    timing = []
    for sun, az in pairs:
        e, a = math.radians(sun), math.radians(az)
        direction = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
        cam.location = centre + 10.0 * direction
        cam.rotation_quaternion = (-direction).to_track_quat("-Z", "Y")

        tag = f"id_s{sun:04.1f}_a{az:05.1f}"
        sc.render.filepath = os.path.join(args.out, tag + ".png")
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_s = time.perf_counter() - t0

        sidecar = dict(sun=float(sun), azimuth=az, res=args.res,
                       extent_m=args.extent, centre_z=float(centre.z),
                       encoding="index = 256*R + G", n_organs=n,
                       render_s=round(render_s, 6),
                       file=os.path.basename(sc.render.filepath))
        with open(os.path.join(args.out, tag + ".json"), "w", encoding="utf-8") as fh:
            json.dump(sidecar, fh, indent=1)
        timing.append({"sun": float(sun), "azimuth": float(az),
                       "render_s": round(render_s, 6)})
        print(f"[id] {sc.render.filepath}  ({n} organs, extent {args.extent} m, "
              f"{render_s:.3f}s)")

    if len(pairs) > 1:
        timing_path = os.path.join(args.out, "timing.json")
        with open(timing_path, "w", encoding="utf-8") as fh:
            json.dump({"res": args.res, "extent_m": args.extent,
                       "n_poses": len(pairs),
                       "per_pose": timing,
                       "render_total_s": round(sum(t["render_s"] for t in timing), 6),
                       "batch_loop_wall_s": round(time.perf_counter() - batch_t0, 6),
                       "note": "batch_loop_wall_s starts after scene import/material setup; "
                               "external wall time also includes Blender startup and scene load"},
                      fh, indent=1)


if __name__ == "__main__":
    main()
