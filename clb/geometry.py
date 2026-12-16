"""Parametric cotton canopy generator (rules mirror GroIMP/cotton_param/Model.rgg).

Provenance: adapted 2026-12-13 from the ICME working copy
(`ICME/cotton_icme/cotton/model.py`), which mirrors the RGG model one-to-one.
This repository is the canonical home from v0.1 on; the ICME copy is frozen.

Units: metres, degrees. Thermal time: degC·d.

Organ types
-----------
stem      main-stem internode
branch    sympodial branch internode
leaf      leaf blade (one quad strip)
boll      square / flower / green boll / open boll (stage 0..3)
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


# --------------------------------------------------------------------------- #
# parameters
# --------------------------------------------------------------------------- #
@dataclass
class Params:
    # canopy layout
    density: float = 18.0        # plants per m2 (1.8e5 / ha)
    row_spacing: float = 0.76    # m
    n_rows: int = 2
    n_per_row: int = 7
    seed: int = 0
    jitter: bool = True          # plant-to-plant variability

    # architecture (same names as parameters.rgg)
    n_nodes: int = 18
    topping_node: int = 0        # >0: stop the main stem after this node
    first_fruit: int = 6
    fruit_every: int = 2
    sympod_nodes: int = 3

    internode_len: float = 0.045
    internode_dia: float = 0.010
    branch_len: float = 0.055
    branch_dia: float = 0.006
    leaf_len: float = 0.120
    leaf_pitch: float = 68.0   # leaf angle below horizontal (deg)
    internode_taper: float = 0.0  # 0 = uniform internodes, 0.4 = top ones 40% shorter
    # fruit-branch gradients: real canopies have longer, flatter lower branches.
    # 0 keeps the calibrated E1-E3 canopy; E4 (the PADA plane) needs them.
    branch_len_grad: float = 0.0    # +0.5: bottom branches 1.5x, top 0.5x
    branch_angle_grad: float = 0.0  # +20: bottom branches 20 deg flatter
    branch_len_bulge: float = 0.0   # +0.5: middle branches 1.5x (a waist-free profile)
    defoliation: float = 0.0   # 0 = intact canopy, 1 = all leaves abscised
    boll_r: float = 0.022
    boll_r_open: float = 0.037   # open boll with lint (measured 75 mm diameter)

    # angles
    phyllotaxis: float = 137.5
    branch_angle_u: float = 60.0     # away from the stem
    branch_angle_l: float = 15.0     # droop
    leaf_angle_l: float = 55.0       # leaf pitch below horizontal
    sympod_zigzag: float = 90.0      # roll between successive sympod nodes

    # phenology (thermal time, degC·d)
    phyllochron: float = 50.0        # per phytomer
    tt_birth: float = 0.0            # thermal time at sowing/emergence
    square_to_open: float = 900.0    # square -> open boll
    stage_bounds: tuple = (0.15, 0.30, 0.72)  # fractions of square_to_open


# --------------------------------------------------------------------------- #
# turtle
# --------------------------------------------------------------------------- #
class Turtle:
    """Position + orthonormal frame (h = heading, l = left, u = up)."""

    __slots__ = ("p", "h", "l", "u")

    def __init__(self, p, h, l, u):
        self.p = np.asarray(p, float)
        self.h = np.asarray(h, float)
        self.l = np.asarray(l, float)
        self.u = np.asarray(u, float)

    def copy(self) -> "Turtle":
        return Turtle(self.p.copy(), self.h.copy(), self.l.copy(), self.u.copy())

    def move(self, d: float) -> None:
        self.p = self.p + d * self.h

    def _rot(self, axis: str, deg: float) -> None:
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        if axis == "h":       # roll
            v1, v2 = self.l, self.u
        elif axis == "l":     # pitch
            v1, v2 = self.h, self.u
        else:                 # yaw around u
            v1, v2 = self.h, self.l
        v1n = c * v1 - s * v2 if axis != "l" else c * v1 + s * v2
        v2n = s * v1 + c * v2 if axis != "l" else -s * v1 + c * v2
        if axis == "h":
            self.l, self.u = _unit(v1n), _unit(v2n)
        elif axis == "l":
            self.h, self.u = _unit(v1n), _unit(v2n)
        else:
            self.h, self.l = _unit(v1n), _unit(v2n)

    def roll(self, deg):  self._rot("h", deg)
    def pitch(self, deg): self._rot("l", deg)
    def yaw(self, deg):   self._rot("u", deg)


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


# --------------------------------------------------------------------------- #
# organ primitives -> triangles
# --------------------------------------------------------------------------- #
@dataclass
class Organ:
    kind: str
    plant: int
    stage: int
    tt_birth: float
    verts: np.ndarray      # (n, 3) world coords
    faces: np.ndarray      # (m, 3) indices into verts
    area: float            # approximate projected area (m2), scale reference
    group: int = -1        # fruit-branch id within the plant (-1: not a branch)


def _cyl(p0, p1, r0, r1, sides=6):
    """Tapered cylinder from p0 to p1 (no caps)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    ax = _unit(p1 - p0)
    ref = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = _unit(np.cross(ax, ref))
    e2 = np.cross(ax, e1)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2
    v = np.vstack([p0 + r0 * ring, p1 + r1 * ring])
    f = []
    for i in range(sides):
        j = (i + 1) % sides
        f.append([i, j, sides + j])
        f.append([i, sides + j, sides + i])
    return v, np.array(f, int)


def _quad(a, b, c, d):
    v = np.array([a, b, c, d], float)
    f = np.array([[0, 1, 2], [0, 2, 3]], int)
    return v, f


def _sphere(center, r, nu=6, nv=4):
    """Low-poly UV sphere (open ends closed by fans)."""
    th = np.linspace(0, np.pi, nv + 1)
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    pts = []
    for t in th[1:-1]:
        for p in ph:
            pts.append(center + r * np.array([np.sin(t) * np.cos(p),
                                              np.sin(t) * np.sin(p),
                                              np.cos(t)]))
    top = center + r * np.array([0, 0, 1.0])
    bot = center - r * np.array([0, 0, 1.0])
    v = np.vstack([top, np.array(pts), bot])
    f = []
    ring0 = 1
    for j in range(nu):
        f.append([0, ring0 + j, ring0 + (j + 1) % nu])
    for i in range(nv - 2):
        a0 = ring0 + i * nu
        b0 = ring0 + (i + 1) * nu
        for j in range(nu):
            j2 = (j + 1) % nu
            f.append([a0 + j, b0 + j, b0 + j2])
            f.append([a0 + j, b0 + j2, a0 + j2])
    last = len(v) - 1
    a0 = ring0 + (nv - 2) * nu
    for j in range(nu):
        f.append([a0 + j, last, a0 + (j + 1) % nu])
    return v, np.array(f, int)


def _stage_from_age(age: float, p: Params) -> int:
    f = max(0.0, min(0.999, age / max(p.square_to_open, 1e-6)))
    b0, b1, b2 = p.stage_bounds
    if f < b0:
        return 0     # square
    if f < b1:
        return 1     # flower
    if f < b2:
        return 2     # green boll
    return 3         # open boll


# --------------------------------------------------------------------------- #
# plant builder
# --------------------------------------------------------------------------- #
def _add_stem_segment(organs, t: Turtle, length, dia, tt, kind="stem", plant=0,
                      stage=-1, group=-1):
    p0 = t.p
    p1 = t.p + length * t.h
    v, f = _cyl(p0, p1, dia / 2, dia / 2 * 0.95)
    organs.append(Organ(kind, plant, stage, tt, v, f, area=length * dia, group=group))
    return p1


def _add_leaf(organs, t: Turtle, size, tt, plant, pitch_deg=55.0, droop=0.35):
    """Leaf blade as a 3-quad strip with a slight droop (6 triangles)."""
    t2 = t.copy()
    t2.pitch(90.0 - pitch_deg)     # leaf sticks out below horizontal
    base = t2.p
    d = t2.h
    side = _unit(np.cross(d, t2.u))
    w0 = size * 0.80
    verts = []
    n_seg = 3
    for k in range(n_seg + 1):
        s = k / n_seg
        # width profile: widest at 40 % of the blade
        width = w0 * (0.35 + 0.9 * math.sin(math.pi * min(1.0, s + 0.12)))
        drop = -droop * size * s * s
        c = base + s * size * d + np.array([0.0, 0.0, drop])
        verts.append((c - 0.5 * width * side, c + 0.5 * width * side))
    v = []
    for left, right in verts:
        v += [left, right]
    v = np.array(v, float)
    f = []
    for k in range(n_seg):
        a, b = 2 * k, 2 * k + 1
        c, d2 = 2 * k + 2, 2 * k + 3
        f += [[a, b, d2], [a, d2, c]]
    organs.append(Organ("leaf", plant, -1, tt, v, np.array(f, int),
                        area=0.55 * size * w0))


def build_plant(p: Params, plant_id: int, origin, tt: float, rng=None):
    """Grow one plant to thermal time `tt`; returns list of Organ."""
    organs: list[Organ] = []
    branch_ids: list[int] = []
    t = Turtle(origin, (0, 0, 1), (1, 0, 0), (0, 1, 0))
    rng = rng or np.random.default_rng(p.seed * 1000 + plant_id)

    def jit(rel):
        return 1.0 + (rng.uniform(-rel, rel) if p.jitter else 0.0)

    n_max = p.n_nodes if p.topping_node <= 0 else min(p.n_nodes, p.topping_node)
    for node in range(1, n_max + 1):
        tt_node = p.tt_birth + node * p.phyllochron
        if tt_node > tt:
            break
        # main stem internode
        frac = (node - 1) / max(1, n_max - 1)
        ln = p.internode_len * (1.0 - p.internode_taper * frac) * jit(0.12)
        _add_stem_segment(organs, t, ln, p.internode_dia, tt_node,
                          "stem", plant_id)
        t.move(ln)

        # leaf
        _add_leaf(organs, t.copy(), p.leaf_len * jit(0.15), tt_node, plant_id,
                  pitch_deg=p.leaf_pitch + rng.uniform(-8, 8))

        # fruiting branch
        if node >= p.first_fruit and (node - p.first_fruit) % p.fruit_every == 0:
            gid = len(branch_ids)
            branch_ids.append(node)
            frac_top = (node - p.first_fruit) / max(1, n_max - p.first_fruit)
            grad = 1.0 - 2.0 * min(1.0, max(0.0, frac_top))   # 1 at bottom, 0 at top
            bt = t.copy()
            bt.pitch(-(p.branch_angle_u + p.branch_angle_grad * grad + rng.uniform(-5, 5)))
            bt.roll(p.branch_angle_l + rng.uniform(-5, 5))
            for seg in range(p.sympod_nodes):
                tt_seg = tt_node + seg * p.phyllochron
                if tt_seg > tt:
                    break
                shape = (1.0 + p.branch_len_grad * (2.0 * grad - 1.0)
                         + p.branch_len_bulge * (1.0 - 4.0 * (grad - 0.5) ** 2))
                bl = p.branch_len * shape * jit(0.12)
                _add_stem_segment(organs, bt, bl, p.branch_dia,
                                  tt_seg, "branch", plant_id, group=gid)
                bt.move(bl)
                _add_leaf(organs, bt.copy(), p.leaf_len * 0.85 * jit(0.15),
                          tt_seg, plant_id,
                          pitch_deg=p.leaf_pitch + 4.0 + rng.uniform(-8, 8))
                # boll in the axil
                bb = bt.copy()
                bb.pitch(-60.0)
                bb.move(0.015)
                stage = _stage_from_age(tt - tt_seg, p)
                r = (p.boll_r_open if stage == 3 else p.boll_r) * jit(0.10)
                v, f = _sphere(bb.p, r)
                organs.append(Organ("boll", plant_id, stage,
                                    tt_seg, v, f, area=math.pi * r * r))
                bt.roll(p.sympod_zigzag)

        # phyllotaxis
        t.roll(p.phyllotaxis)

    # defoliation: oldest (lowest) leaves abscise first
    if p.defoliation > 0:
        leaves = [i for i, o in enumerate(organs) if o.kind == "leaf"]
        leaves.sort(key=lambda i: organs[i].tt_birth)
        k = int(round(min(1.0, p.defoliation) * len(leaves)))
        drop = set(leaves[:k])
        organs = [o for i, o in enumerate(organs) if i not in drop]
    return organs


# --------------------------------------------------------------------------- #
# canopy
# --------------------------------------------------------------------------- #
def in_row_spacing(p: Params) -> float:
    return 1.0 / (p.density * p.row_spacing)


def build_canopy(p: Params, tt: float):
    """Small plot: n_rows x n_per_row, centred on the origin."""
    organs = []
    sx = in_row_spacing(p)
    xs = (np.arange(p.n_per_row) - (p.n_per_row - 1) / 2.0) * sx
    ys = (np.arange(p.n_rows) - (p.n_rows - 1) / 2.0) * p.row_spacing
    pid = 0
    for y in ys:
        for x in xs:
            rng = np.random.default_rng(p.seed * 7919 + pid)
            organs += build_plant(p, pid, (x, y, 0.0), tt, rng)
            pid += 1
    return organs


def leaf_area_index(p: Params, tt: float) -> float:
    """Diagnostic: leaf area per ground area (should be ~2-5 for cotton)."""
    organs = build_canopy(p, tt)
    leaf = sum(o.area for o in organs if o.kind == "leaf")
    ground = p.n_rows * p.n_per_row * p.row_spacing * in_row_spacing(p)
    return leaf / ground


def to_triangles(organs):
    """Flatten organs -> (T,3,3) triangles and (T,) organ index."""
    tris, idx = [], []
    for i, o in enumerate(organs):
        f = o.faces
        tris.append(o.verts[f])
        idx.append(np.full(len(f), i, dtype=np.int32))
    if not tris:
        return np.zeros((0, 3, 3)), np.zeros(0, np.int32)
    return np.concatenate(tris, 0), np.concatenate(idx, 0)


def plot_extent(p: Params) -> tuple[float, float]:
    """(x, y) footprint of the generated plot, in metres."""
    return (p.n_per_row * in_row_spacing(p), p.n_rows * p.row_spacing)


def canopy_height(organs) -> float:
    """Tallest organ vertex, in metres."""
    return max((float(o.verts[:, 2].max()) for o in organs), default=0.0)


def ground_area(p: Params) -> float:
    """Ground area represented by the plot, in m2 (for LAI-like diagnostics)."""
    x, y = plot_extent(p)
    return x * y

def crown_radius(organs, p: Params) -> dict:
    """Widest plant's crown radius, in metres, split by direction.

    Cross-row extent is what decides whether the rows close (row spacing 0.76 m
    means a radius of 0.38 m touches the neighbour row); in-row extent is bounded
    by the neighbouring plant instead, so the two are not interchangeable.

    Each plant's base is the mean of its vertices below z = 2 cm (the stem starts
    at the origin); the radius is measured from that base.
    """
    by_plant: dict[int, list] = {}
    for o in organs:
        by_plant.setdefault(int(o.plant), []).append(o)

    cross = in_row = 0.0
    for orgs in by_plant.values():
        v = np.concatenate([o.verts for o in orgs])
        base = v[v[:, 2] < 0.02]
        if len(base):
            x0, y0 = float(base[:, 0].mean()), float(base[:, 1].mean())
        else:
            x0, y0 = float(v[:, 0].mean()), float(v[:, 1].mean())
        cross = max(cross, float(np.abs(v[:, 1] - y0).max()))
        in_row = max(in_row, float(np.abs(v[:, 0] - x0).max()))
    return {"cross_row": cross, "in_row": in_row,
            "closure_ratio": cross / (p.row_spacing / 2.0)}


def crown_width(organs, p: Params) -> dict:
    """Diameter version of `crown_radius`, for papers that quote a width."""
    r = crown_radius(organs, p)
    return {"cross_row": 2 * r["cross_row"], "in_row": 2 * r["in_row"],
            "closure_ratio": r["closure_ratio"]}
