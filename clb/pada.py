"""PADA: the plant-architecture decision angle of Xu et al. (2026).

The phenotype paper classifies a cotton plant by two angles built from the mean
fruit-branch horizontal distance (FBHD) of the top, middle and bottom third:

    alpha = atan((d2 - d1) / (0.5 * PH))      d1 top, d2 middle
    beta  = atan((d2 - d3) / (0.5 * PH))      d3 bottom

Nine regions of the (alpha, beta) plane then get names (their Table 1).  We do
not have a machine-readable copy of that table -- only OCR -- so this module
partitions the plane by the **geometric** meaning of the two angles and maps the
regions to the paper's names in `PAPER_NAME`.  The mapping is our reading of the
silhouettes; no number in the paper depends on which name a region gets.

Geometric labels (the ones stored in results):

    straight       both halves vertical
    widest_mid     middle wider than top and bottom      (shuttle)
    narrow_mid     middle narrower than top and bottom   (sandglass)
    widens_down    middle wider than top, bottom wider than middle  (tower)
    narrows_down   the reverse                           (inverted tower)
    taper_top      bottom straight, top narrower         (bullet)
    flare_top      bottom straight, top wider            (triangular funnel)
    taper_bottom   top straight, bottom narrower         (inverted triangular funnel)
    flare_bottom   top straight, bottom wider            (gyro)
"""

from __future__ import annotations

import math

import numpy as np

REGIONS = ("straight", "widest_mid", "narrow_mid", "widens_down", "narrows_down",
           "taper_top", "flare_top", "taper_bottom", "flare_bottom")

PAPER_NAME = {
    "straight": "cylindrical",
    "widest_mid": "shuttle",
    "narrow_mid": "sandglass",
    "widens_down": "tower",
    "narrows_down": "inverted tower",
    "taper_top": "bullet",
    "flare_top": "triangular funnel",
    "taper_bottom": "inverted triangular funnel",
    "flare_bottom": "gyro",
}

FLAT_DEG = 5.0


def classify(alpha: float, beta: float) -> str:
    """Region of the (alpha, beta) plane, by sign and the 5 deg flat band."""
    fa = abs(alpha) < FLAT_DEG
    fb = abs(beta) < FLAT_DEG
    if fa and fb:
        return "straight"
    if fa:
        return "taper_bottom" if beta > 0 else "flare_bottom"
    if fb:
        return "taper_top" if alpha > 0 else "flare_top"
    if alpha > 0 and beta > 0:
        return "widest_mid"
    if alpha < 0 and beta < 0:
        return "narrow_mid"
    return "widens_down" if alpha > 0 else "narrows_down"


def plant_base_xy(organs, plant_id: int) -> tuple[float, float]:
    v = np.concatenate([o.verts for o in organs if o.plant == plant_id])
    low = v[v[:, 2] < 0.02]
    if not len(low):
        return float(v[:, 0].mean()), float(v[:, 1].mean())
    return float(low[:, 0].mean()), float(low[:, 1].mean())


def angles(organs, plant_id: int, height: float) -> tuple[float, float, dict]:
    """(alpha, beta, detail) for one plant, in degrees."""
    x0, y0 = plant_base_xy(organs, plant_id)
    by_group: dict[int, list] = {}
    for o in organs:
        if o.kind == "branch" and o.plant == plant_id and o.group >= 0:
            by_group.setdefault(o.group, []).append(o)

    branches = []
    for gid, segs in sorted(by_group.items()):
        v = np.concatenate([s.verts for s in segs])
        branches.append({"group": gid, "z": float(v[:, 2].mean()),
                         "fhbd": float(np.max(np.hypot(v[:, 0] - x0, v[:, 1] - y0)))})

    if len(branches) < 3:
        return float("nan"), float("nan"), {"branches": branches}

    z = np.array([b["z"] for b in branches])
    f = np.array([b["fhbd"] for b in branches])
    edges = np.array([z.min() - 1e-6, np.quantile(z, 1 / 3),
                      np.quantile(z, 2 / 3), z.max() + 1e-6])
    means = []
    for i in range(3):                       # bottom, middle, top
        m = (z >= edges[i]) & (z < edges[i + 1])
        means.append(float(f[m].mean()) if m.any() else float("nan"))
    d3, d2, d1 = means

    half = 0.5 * max(height, 1e-6)
    alpha = math.degrees(math.atan2(d2 - d1, half))
    beta = math.degrees(math.atan2(d2 - d3, half))
    return alpha, beta, {"d1_top": d1, "d2_mid": d2, "d3_bottom": d3,
                         "height": height, "branches": branches}


def canopy_pada(organs, height: float) -> dict:
    """Median plant's (alpha, beta) and the per-plant table."""
    per_plant = []
    for pid in sorted({o.plant for o in organs}):
        a, b, _ = angles(organs, pid, height)
        if a == a and b == b:
            per_plant.append({"plant": int(pid), "alpha": round(a, 2), "beta": round(b, 2),
                              "region": classify(a, b)})
    if not per_plant:
        return {"alpha": float("nan"), "beta": float("nan"),
                "region": "unknown", "plants": []}
    a = float(np.median([p["alpha"] for p in per_plant]))
    b = float(np.median([p["beta"] for p in per_plant]))
    return {"alpha": round(a, 2), "beta": round(b, 2), "region": classify(a, b),
            "plants": per_plant}
