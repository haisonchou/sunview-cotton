"""Real scan vs twin, same camera, same sun (docs/09).

    blender -b -P blender/real_vs_twin.py -- --mode real --out out/real_twin --res 768
    blender -b -P blender/real_vs_twin.py -- --mode twin --scene out/twin_single --out out/real_twin --res 768

Both modes share the camera (ortho, azimuth 35 deg, elevation 14 deg, 1.15 m field),
the sun (50 deg / 130 deg), the sky and the ground plane, so the only difference in
the two images is the plant itself.

The scan is rendered as instanced icospheres, one per point, split into two objects:
white lint and the rest (see tools/scan_split.py).  Colours are per object, because a
per-point colour does not survive instancing reliably.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

POINT_RADIUS = 0.0032


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["real", "twin"])
    ap.add_argument("--scene", default="out/twin_single")
    ap.add_argument("--scan", default="out/real_twin")
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", type=int, default=768)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--sun", type=float, default=50.0)
    ap.add_argument("--azimuth", type=float, default=130.0)
    ap.add_argument("--view-azimuth", type=float, default=35.0)
    ap.add_argument("--view-elev", type=float, default=14.0)
    ap.add_argument("--extent", type=float, default=1.15)
    ap.add_argument("--exposure", type=float, default=-0.6)
    return ap.parse_args(argv)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def world_sky(sun_elev, sun_az):
    world = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for name in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING"):
        try:
            sky.sky_type = name
            break
        except TypeError:
            continue
    sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(90.0 - sun_az)
    bg.inputs["Strength"].default_value = 0.15
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_sun(elev, az, energy=4.5):
    d = bpy.data.lights.new("Sun", type="SUN")
    d.energy = energy
    d.angle = math.radians(1.5)
    ob = bpy.data.objects.new("Sun", d)
    bpy.context.collection.objects.link(ob)
    e, a = math.radians(elev), math.radians(az)
    direction = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = direction.to_track_quat("Z", "Y")


def add_ground():
    mesh = bpy.data.meshes.new("ground")
    mesh.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", mesh)
    bpy.context.collection.objects.link(ob)
    mat = bpy.data.materials.new("soil")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.17, 0.15, 0.13, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.9
    mesh.materials.append(mat)


def solid_material(name, rgb, rough=0.75, translucent=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if translucent > 0:
        mix = nt.nodes.new("ShaderNodeMixShader")
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        diff.inputs["Color"].default_value = (*rgb, 1.0)
        trans.inputs["Color"].default_value = (*rgb, 1.0)
        mix.inputs["Fac"].default_value = translucent
        nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def camera(args, target_z=0.42):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = args.extent
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    az, el = math.radians(args.view_azimuth), math.radians(args.view_elev)
    direction = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
    target = Vector((0.0, 0.0, target_z))
    cam.location = target + 6.0 * direction
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = direction.to_track_quat("Z", "Y")
    bpy.context.scene.camera = cam


def instanced_points(ply_path, material, radius=POINT_RADIUS):
    """Import a PLY and replace its vertices with instanced icospheres."""
    bpy.ops.wm.ply_import(filepath=ply_path)
    ob = bpy.context.object
    ob.name = os.path.basename(ply_path)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(0, 0, -50))
    proto = bpy.context.object
    proto.name = "proto_" + os.path.basename(ply_path)
    proto.hide_render = True
    proto.data.materials.append(material)

    ng = bpy.data.node_groups.new("pc_" + ob.name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = ng.nodes
    gin = n.new("NodeGroupInput")
    gout = n.new("NodeGroupOutput")
    m2p = n.new("GeometryNodeMeshToPoints")
    iop = n.new("GeometryNodeInstanceOnPoints")
    info = n.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = proto
    iop.inputs["Scale"].default_value = (radius, radius, radius)
    ng.links.new(gin.outputs[0], m2p.inputs["Mesh"])
    ng.links.new(m2p.outputs["Points"], iop.inputs["Points"])
    ng.links.new(info.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(iop.outputs["Instances"], gout.inputs[0])

    mod = ob.modifiers.new("points", "NODES")
    mod.node_group = ng
    return ob


def build_real(args):
    instanced_points(os.path.join(args.scan, "scan_lint.ply"),
                     solid_material("lint", (0.86, 0.84, 0.79), rough=0.9))
    instanced_points(os.path.join(args.scan, "scan_plant.ply"),
                     solid_material("plant", (0.105, 0.070, 0.045), rough=0.85))


def build_twin(args):
    bpy.ops.wm.obj_import(filepath=os.path.join(args.scene, "scene.obj"),
                          forward_axis="Y", up_axis="Z")
    leaf = solid_material("leaf", (0.085, 0.190, 0.045), translucent=0.22)
    bark = solid_material("bark", (0.20, 0.13, 0.08))
    boll = solid_material("boll", (0.94, 0.915, 0.855), translucent=0.45)
    import json
    meta = json.load(open(os.path.join(args.scene, "organs.json")))
    organs = meta["organs"]
    for ob in bpy.data.objects:
        if not ob.name.startswith("organ_"):
            continue
        idx = int(ob.name.split("_")[1])
        kind = organs[idx]["kind"] if idx < len(organs) else "leaf"
        stage = organs[idx]["stage"] if idx < len(organs) else 0
        mat = leaf if kind == "leaf" else bark
        if kind == "boll":
            mat = boll if stage == 3 else solid_material("green_boll", (0.24, 0.35, 0.12))
        ob.data.materials.clear()
        ob.data.materials.append(mat)


def main():
    args = parse_args()
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)
    reset()
    world_sky(args.sun, args.azimuth)
    add_sun(args.sun, args.azimuth)
    add_ground()
    if args.mode == "real":
        args.scan = os.path.abspath(args.scan)
        build_real(args)
    else:
        args.scene = os.path.abspath(args.scene)
        build_twin(args)
    camera(args)

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = args.res
    sc.render.resolution_y = args.res
    sc.render.resolution_percentage = 100
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = args.exposure
    path = os.path.join(args.out, f"{args.mode}.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[rvt] {path}")


if __name__ == "__main__":
    main()
