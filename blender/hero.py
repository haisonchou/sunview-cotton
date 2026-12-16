"""The hero figure: one canopy, three readings (issue #8).

    blender -b -P blender/hero.py -- --scene out/hero --out out/hero --pose 17 \
            --sun 69 --azimuth 135 --res 1024 --samples 128

Renders, from one camera and one geometry:

1. `hero_rgb.png`   photograph-like: Nishita sky, sun lamp, leaf translucency,
                    a mulch/soil ground;
2. `hero_dose.png`  the light budget: every organ emits its own daily dose,
                    black world, Standard view transform;
3. `hero_xray.png`  the same dose colours but with the leaves at 35% opacity,
                    so the bolls underneath become readable.

The three images are pixel-identical in framing (same camera object), which is
what lets the caption claim "same canopy, same camera".
"""

import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

# magma, sampled at five stops -- the same sequential map the paper's heatmap uses
CMAP = [(0.001, 0.000, 0.014), (0.222, 0.035, 0.386), (0.716, 0.215, 0.475),
        (0.987, 0.652, 0.211), (0.988, 0.998, 0.645)]


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pose", type=int, default=9)
    ap.add_argument("--sun", type=float, default=69.0)
    ap.add_argument("--azimuth", type=float, default=135.0)
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--samples", type=int, default=128)
    ap.add_argument("--device", default="CPU", choices=["CPU", "GPU"])
    ap.add_argument("--leaf-alpha", type=float, default=0.35)
    ap.add_argument("--hide-bolls", action="store_true")
    ap.add_argument("--engine", default="CYCLES", choices=["CYCLES", "EEVEE"])
    ap.add_argument("--volume", type=float, default=0.0,
                    help="density of a volume domain around the canopy (0 = off)")
    ap.add_argument("--dose-max", type=float, default=None,
                    help="fixed normalisation, for comparable panels")
    return ap.parse_args(argv)


def colormap(t):
    t = max(0.0, min(1.0, t))
    x = t * (len(CMAP) - 1)
    i = min(int(x), len(CMAP) - 2)
    f = x - i
    return tuple(CMAP[i][k] * (1 - f) + CMAP[i + 1][k] * f for k in range(3))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_scene(scene_dir):
    bpy.ops.wm.obj_import(filepath=os.path.join(scene_dir, "scene.obj"),
                          forward_axis="Y", up_axis="Z")
    meta = json.load(open(os.path.join(scene_dir, "organs.json")))
    return meta


# --------------------------------------------------------------------------- #
# worlds
# --------------------------------------------------------------------------- #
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
    # Blender 5.x renamed the physical sky: MULTIPLE_SCATTERING replaces NISHITA
    for name in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING"):
        try:
            sky.sky_type = name
            break
        except TypeError:
            continue
    sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(90.0 - sun_az)
    try:
        sky.sun_intensity = 0.0          # the sun lamp carries the direct beam
    except AttributeError:
        pass
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def world_black(strength=0.02):
    world = bpy.data.worlds.new("Black")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs[1].default_value = strength


def add_volume(density: float, size: float = 3.0):
    """Haze inside a cube around the canopy; the sun then draws visible shafts."""
    mesh = bpy.data.meshes.new("haze")
    h = size / 2
    verts = [(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0),
             (-h, -h, size), (h, -h, size), (h, h, size), (-h, h, size)]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("haze", mesh)
    bpy.context.collection.objects.link(ob)
    mat = bpy.data.materials.new("haze")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = 0.3
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    mesh.materials.append(mat)
    return ob


def remove_volume():
    for ob in list(bpy.data.objects):
        if ob.name.startswith("haze"):
            bpy.data.objects.remove(ob, do_unlink=True)


def add_sun(elev_deg, az_deg, energy=3.2):
    d = bpy.data.lights.new("Sun", type="SUN")
    d.energy = energy
    d.angle = math.radians(1.0)
    ob = bpy.data.objects.new("Sun", d)
    bpy.context.collection.objects.link(ob)
    e, a = math.radians(elev_deg), math.radians(az_deg)
    direction = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = direction.to_track_quat("Z", "Y")
    return ob


# --------------------------------------------------------------------------- #
# materials
# --------------------------------------------------------------------------- #
def _diffuse(col):
    n = bpy.data.materials.new("m")
    n.use_nodes = True
    nt = n.node_tree
    for x in list(nt.nodes):
        nt.nodes.remove(x)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    bsdf.inputs["Color"].default_value = (*col, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return n


def mat_leaf():
    m = bpy.data.materials.new("leaf")
    m.use_nodes = True
    nt = m.node_tree
    for x in list(nt.nodes):
        nt.nodes.remove(x)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    col = (0.085, 0.190, 0.045, 1.0)
    diff.inputs["Color"].default_value = col
    trans.inputs["Color"].default_value = (0.13, 0.26, 0.05, 1.0)
    mix.inputs["Fac"].default_value = 0.22
    nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_open_boll():
    m = bpy.data.materials.new("open")
    m.use_nodes = True
    nt = m.node_tree
    for x in list(nt.nodes):
        nt.nodes.remove(x)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    diff.inputs["Color"].default_value = (0.94, 0.915, 0.855, 1.0)
    trans.inputs["Color"].default_value = (0.97, 0.95, 0.90, 1.0)
    mix.inputs["Fac"].default_value = 0.45
    nt.links.new(diff.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_soil():
    """Bare soil with soft row relief: no bright bands, no zebra crossing."""
    m = bpy.data.materials.new("soil")
    m.use_nodes = True
    nt = m.node_tree
    for x in list(nt.nodes):
        nt.nodes.remove(x)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    coarse = nt.nodes.new("ShaderNodeTexNoise")
    coarse.inputs["Scale"].default_value = 3.0
    coarse.inputs["Detail"].default_value = 6.0
    coarse.inputs["Roughness"].default_value = 0.6
    rows = nt.nodes.new("ShaderNodeTexWave")
    rows.wave_type = "BANDS"
    rows.bands_direction = "Y"
    rows.inputs["Scale"].default_value = 4.2          # 0.76 m rows over an 8 m plane
    rows.inputs["Distortion"].default_value = 1.5
    shade = nt.nodes.new("ShaderNodeMixRGB")
    shade.blend_type = "MULTIPLY"
    shade.inputs["Fac"].default_value = 0.45
    nt.links.new(coarse.outputs["Fac"], shade.inputs["Color1"])
    nt.links.new(rows.outputs["Fac"], shade.inputs["Color2"])
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.095, 0.062, 0.035, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.240, 0.163, 0.102, 1.0)
    nt.links.new(shade.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.04
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 55.0
    grain.inputs["Detail"].default_value = 5.0
    nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def assign_normal(meta):
    leaf, open_boll, soil = mat_leaf(), mat_open_boll(), mat_soil()
    bark = _diffuse((0.20, 0.13, 0.08))
    green = _diffuse((0.24, 0.35, 0.12))
    square = _diffuse((0.30, 0.42, 0.16))
    flower = _diffuse((0.85, 0.78, 0.20))
    organs = meta["organs"]
    mats = {}
    for ob in bpy.data.objects:
        if not ob.name.startswith("organ_"):
            continue
        idx = int(ob.name.split("_")[1])
        info = organs[idx]
        kind, stage = info["kind"], info["stage"]
        mat = {"leaf": leaf, "bark": bark}.get(kind)
        if kind == "boll":
            mat = {0: square, 1: flower, 2: green, 3: open_boll}[stage]
        if mat is None:
            mat = green
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        mats[idx] = mat
    return mats


def assign_dose(meta, leaf_alpha=1.0, dose_max=None):
    """Emission from the object colour; leaves can be made translucent."""
    import numpy as np

    organs = meta["organs"]
    doses = [o.get("dose") for o in organs]
    vals = [d for d in doses if d is not None]
    # normalise to the 98th percentile: a handful of top leaves would otherwise
    # flatten everything below them, and the figure is about the gradient
    d98 = float(dose_max) if dose_max else (float(np.percentile(vals, 98)) if vals else 1.0)

    def emission_mat():
        m = bpy.data.materials.new("emit")
        m.use_nodes = True
        nt = m.node_tree
        for x in list(nt.nodes):
            nt.nodes.remove(x)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        emit = nt.nodes.new("ShaderNodeEmission")
        info = nt.nodes.new("ShaderNodeObjectInfo")
        emit.inputs["Strength"].default_value = 1.0
        nt.links.new(info.outputs["Color"], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        return m

    def ghost_mat():
        m = bpy.data.materials.new("ghost")
        m.use_nodes = True
        nt = m.node_tree
        for x in list(nt.nodes):
            nt.nodes.remove(x)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix = nt.nodes.new("ShaderNodeMixShader")
        emit = nt.nodes.new("ShaderNodeEmission")
        info = nt.nodes.new("ShaderNodeObjectInfo")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix.inputs["Fac"].default_value = 1.0 - leaf_alpha
        nt.links.new(info.outputs["Color"], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], mix.inputs[1])
        nt.links.new(clear.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m

    solid, ghost = emission_mat(), ghost_mat()
    for ob in bpy.data.objects:
        if not ob.name.startswith("organ_"):
            continue
        idx = int(ob.name.split("_")[1])
        info = organs[idx]
        if info.get("dose") is None:
            continue
        t = 0.18 + 0.82 * min(1.0, info["dose"] / max(d98, 1e-9))
        ob.color = (*colormap(t), 1.0)
        ob.data.materials.clear()
        use_ghost = info["kind"] == "leaf" and leaf_alpha < 1.0
        ob.data.materials.append(ghost if use_ghost else solid)


def mat_film():
    """White plastic mulch: bright but not specular, so the bolls still separate."""
    m = bpy.data.materials.new("film")
    m.use_nodes = True
    nt = m.node_tree
    for x in list(nt.nodes):
        nt.nodes.remove(x)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.15, 0.145, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.8
    # wrinkles: a sheet of mulch is never flat, and the shading breaks the
    # white-on-white against the bolls
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.02
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def add_ground(meta):
    """One 1.2 m film bed over two rows, 0.3 m soil furrows either side, seed holes.

    The plot is two rows 0.76 m apart, i.e. one bed of the Xinjiang
    "one film, two rows" layout; the furrow half-width (0.15 m) is what is left
    of the 1.5 m bed-to-bed period.
    """
    soil = mat_soil()
    film = mat_film()

    def plane(name, x0, x1, y0, y1, z, mat):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
                         [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(ob)
        ob.data.materials.append(mat)
        return ob

    plane("soil", -40, 40, -40, 40, 0.0, soil)
    # beds repeat every 1.5 m (1.2 m film + 0.3 m furrow); the middle one carries the plot
    for k in range(-26, 27):
        yc = 1.5 * k
        if abs(yc) > 39.0:
            continue
        plane(f"bed_{k}", -40, 40, yc - 0.60, yc + 0.60, 0.006, film)

    # seed holes at each plant base: dark discs just above the film
    for x, y in _plant_bases(meta):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.030,
                                            depth=0.004, location=(x, y, 0.005))
        hole = bpy.context.object
        hole.name = "seed_hole"
        hole.data.materials.append(soil)


def _plant_bases(meta):
    """(x, y) of every plant: mean of its organ-0 vertices below z = 2 cm."""
    bases = []
    seen = set()
    for ob in bpy.data.objects:
        if not ob.name.startswith("organ_"):
            continue
        idx = int(ob.name.split("_")[1])
        info = meta["organs"][idx]
        pid = info["plant"]
        if pid in seen:
            continue
        seen.add(pid)
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        low = [v for v in vs if v.z < 0.02]
        if low:
            bases.append((sum(v.x for v in low) / len(low), sum(v.y for v in low) / len(low)))
    return bases


# --------------------------------------------------------------------------- #
# camera / render
# --------------------------------------------------------------------------- #
def camera_from_pose(pose):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.lens = 24.0 / (2.0 * math.tan(math.radians(pose["fov_y_deg"]) / 2.0))
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    pos, target = Vector(pose["pos"]), Vector(pose["target"])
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


def setup_render(args, view_transform="AgX"):
    sc = bpy.context.scene
    if getattr(args, "engine", "CYCLES") == "EEVEE":
        for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                sc.render.engine = name
                break
            except TypeError:
                continue
        sc.eevee.taa_render_samples = args.samples
    else:
        sc.render.engine = "CYCLES"
        sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = args.res
    sc.render.resolution_y = args.res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = view_transform
    sc.view_settings.look = "None"
    sc.render.dither_intensity = 0.0
    sc.cycles.device = args.device
    if args.device == "GPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = True
    return sc


def render_to(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[hero] {path}")


def main():
    args = parse_args()
    args.scene = os.path.abspath(args.scene)
    args.out = os.path.abspath(args.out)
    os.makedirs(args.out, exist_ok=True)

    reset()
    meta = import_scene(args.scene)
    poses = json.load(open(os.path.join(args.scene, "poses.json")))
    pose = next(p for p in poses if p["i"] == args.pose)

    # --- panel a: photograph-like ------------------------------------------ #
    world_sky(args.sun, args.azimuth)
    add_sun(args.sun, args.azimuth)
    add_ground(meta)
    assign_normal(meta)
    if getattr(args, "volume", 0.0):
        add_volume(args.volume)
    sc = setup_render(args, "AgX")
    sc.camera = camera_from_pose(pose)
    render_to(sc, os.path.join(args.out, "hero_rgb.png"))
    remove_volume()

    if args.hide_bolls:
        bolls = {i for i, o in enumerate(meta["organs"]) if o.get("kind") == "boll"}
        for i in bolls:
            ob = bpy.data.objects.get(f"organ_{i}")
            if ob:
                bpy.data.objects.remove(ob, do_unlink=True)

    # --- panel b: dose ------------------------------------------------------ #
    for ob in list(bpy.data.objects):
        if ob.type in {"LIGHT"}:
            bpy.data.objects.remove(ob, do_unlink=True)
        elif ob.type == "MESH" and not ob.name.startswith("organ_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    world_black()
    assign_dose(meta, leaf_alpha=1.0, dose_max=args.dose_max)
    sc = setup_render(args, "Standard")
    sc.render.film_transparent = False
    sc.camera = camera_from_pose(pose)
    render_to(sc, os.path.join(args.out, "hero_dose.png"))

    # --- panel c: dose through translucent leaves --------------------------- #
    assign_dose(meta, leaf_alpha=args.leaf_alpha, dose_max=args.dose_max)
    render_to(sc, os.path.join(args.out, "hero_xray.png"))


if __name__ == "__main__":
    main()
