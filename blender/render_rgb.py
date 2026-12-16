"""Headless Blender renderer for a canopy exported by `python -m clb export`.

    blender -b -P blender/render_rgb.py -- --scene out/scene_base --out out/rgb \
            --res 512 --samples 32 --sun 69 --azimuth 135

Two modes:

* default  -- photograph-like RGB, one Principled material per organ kind/stage;
* --dose   -- the "light X-ray": every organ emits its own dose (colormap on the
              object colour, read by an Object Info node), so the render *is* the
              light budget.  Combine with a low `--leaf-alpha` to see through the
              canopy.

`organs.json` is written by `clb.scene.write_organs`; when `--dose` is used the
file carries a per-organ `dose` field.  Camera poses come from `poses.json`, and
they are the same camera parameters the numpy rasteriser used, so an RGB frame
and its instance-ID buffer stay pixel-aligned.
"""

import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

# turbo-like colormap anchors (dark blue -> red), enough for a paper figure
CMAP = [(0.19, 0.07, 0.23), (0.10, 0.35, 0.60), (0.10, 0.62, 0.45),
        (0.75, 0.72, 0.10), (0.90, 0.35, 0.05)]


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=int, default=512)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--device", default="CPU", choices=["CPU", "GPU"])
    ap.add_argument("--sun", type=float, default=69.0)
    ap.add_argument("--azimuth", type=float, default=135.0)
    ap.add_argument("--dose", action="store_true")
    ap.add_argument("--leaf-alpha", type=float, default=1.0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--indices", default="")
    return ap.parse_args(argv)


def colormap(t):
    t = max(0.0, min(1.0, t))
    x = t * (len(CMAP) - 1)
    i = min(int(x), len(CMAP) - 2)
    f = x - i
    return tuple(CMAP[i][k] * (1 - f) + CMAP[i + 1][k] * f for k in range(3))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_world(strength=1.0):
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.68, 0.85, 1.0)
    bg.inputs[1].default_value = strength


def add_sun(elev_deg, az_deg, energy=4.0):
    d = bpy.data.lights.new("Sun", type="SUN")
    d.energy = energy
    d.angle = math.radians(2.0)
    ob = bpy.data.objects.new("Sun", d)
    bpy.context.collection.objects.link(ob)
    e, a = math.radians(elev_deg), math.radians(az_deg)
    direction = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return ob


COLORS = {"bark": (0.30, 0.22, 0.14), "leaf": (0.16, 0.30, 0.09),
          "boll_0": (0.30, 0.40, 0.15), "boll_1": (0.85, 0.78, 0.20),
          "boll_2": (0.32, 0.45, 0.20), "boll_3": (0.92, 0.91, 0.86)}


def material(key, rgb, rough=0.8, emissive=None, alpha=1.0):
    name = f"{key}_{'emit' if emissive else 'diff'}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if emissive:
        bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.5
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def dose_material():
    """One material for every organ: emission colour comes from the object colour."""
    mat = bpy.data.materials.get("dose")
    if mat:
        return mat
    mat = bpy.data.materials.new("dose")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(info.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def assign_materials(meta, args):
    organs = meta["organs"]
    doses = [o.get("dose") for o in organs]
    dmax = max([d for d in doses if d is not None], default=1.0) or 1.0

    n = 0
    for ob in bpy.data.objects:
        if not ob.name.startswith("organ_"):
            continue
        idx = int(ob.name.split("_")[1])
        if idx >= len(organs):
            continue
        info = organs[idx]
        if args.dose and info.get("dose") is not None:
            ob.data.materials.clear()
            ob.data.materials.append(dose_material())
            ob.color = (*colormap(info["dose"] / dmax), 1.0)
        else:
            kind = info["kind"]
            key = f"boll_{info['stage']}" if kind == "boll" else ("bark" if kind in ("stem", "branch") else kind)
            alpha = args.leaf_alpha if kind == "leaf" else 1.0
            ob.data.materials.clear()
            ob.data.materials.append(material(key, COLORS.get(key, (1, 0, 1)), alpha=alpha))
        n += 1
    print(f"[mat] assigned {n} objects (dose={args.dose}, dmax={dmax:.4g})")


def add_ground(size=6.0):
    mesh = bpy.data.meshes.new("ground")
    verts = [(-size, -size, 0.0), (size, -size, 0.0), (size, size, 0.0), (-size, size, 0.0)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(material("soil", (0.24, 0.18, 0.13), rough=0.95))


def setup_render(args):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = args.res
    sc.render.resolution_y = args.res
    sc.render.resolution_percentage = 100
    sc.cycles.device = args.device
    if args.device == "GPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
    if args.dose:
        # emissive organs on a near-black world; Standard view transform keeps the
        # colormap readable (Filmic/AgX desaturates the low end into grey)
        sc.render.film_transparent = False
        sc.view_settings.view_transform = "Standard"
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
        sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.02


def camera_from_pose(pose):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.lens = 24.0 / (2.0 * math.tan(math.radians(pose["fov_y_deg"]) / 2.0))
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)

    pos = Vector(pose["pos"])
    target = Vector(pose["target"])
    f = (target - pos).normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(f.dot(up)) > 0.999:
        up = Vector((0.0, 1.0, 0.0))
    r = f.cross(up).normalized()
    u = r.cross(f).normalized()
    rot = Matrix((r, u, -f)).transposed().to_4x4()
    rot.translation = pos
    cam.matrix_world = rot
    return cam


def main():
    args = parse_args()
    args.scene = os.path.abspath(args.scene)
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)

    clear_scene()
    bpy.ops.wm.obj_import(filepath=os.path.join(args.scene, "scene.obj"),
                          forward_axis="Y", up_axis="Z")
    make_world()
    add_sun(args.sun, args.azimuth)
    meta = json.load(open(os.path.join(args.scene, "organs.json")))
    assign_materials(meta, args)
    if not args.dose:
        add_ground()
    setup_render(args)

    poses = json.load(open(os.path.join(args.scene, "poses.json")))
    if args.indices:
        want = {int(x) for x in args.indices.split(",") if x.strip()}
        poses = [p for p in poses if p["i"] in want]
    elif args.limit:
        poses = poses[: args.limit]

    sc = bpy.context.scene
    for pose in poses:
        cam = camera_from_pose(pose)
        sc.camera = cam
        sc.render.filepath = os.path.join(args.out, f"rgb_{pose['i']:03d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[render] {sc.render.filepath}")
        bpy.data.objects.remove(cam, do_unlink=True)


if __name__ == "__main__":
    main()
