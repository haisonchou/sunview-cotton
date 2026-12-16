"""Organ-level beam budget.

The quantity of interest, for organ *o*, day *d*:

    D_o = sum_h  I(el_h) * A_o^proj(h) * dt_h            [relative energy]

where `A_o^proj(h)` is the organ's **projected area that survives the z-buffer
when seen from the sun** (i.e. the part of the beam it actually intercepts, with
self-shading included), and `I(el)` is a beam weighting:

* `geometric`  I = 1            -- pure exposure time x area (upper bound);
* `clearsky`   I = direct normal irradiance, Meinel clear-sky, normalised to the
                                   extraterrestrial value (zenith 0.70, 15 deg
                                   about 0.42) -- the default and the paper's
                                   convention;
* `pilot`      I = sin(el)      -- the 2026-12-13 pilot's convention.  Kept only
                                   so the pilot can be reproduced; it multiplies
                                   the already-projected area by sin(el) a second
                                   time, so it is NOT a physical irradiance.

Because we render once per sun position, all three weightings come from the same
`A^proj` matrix -- the weighting is a post-hoc choice, so it is cheap to report
the other two as a sensitivity check rather than as a separate experiment.

Normalising by organ area gives `beta_o = D_o / A_o` (per m2 of organ), which is
the number a paper should quote: it does not drift with canopy size.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import geometry, raster, solar

WEIGHTINGS = ("clearsky", "pilot", "geometric")
DEFAULT_WEIGHTING = "clearsky"


# --------------------------------------------------------------------------- #
# beam weighting
# --------------------------------------------------------------------------- #
def direct_normal_rel(elev_deg: float) -> float:
    """Meinel clear-sky direct normal irradiance, normalised to the extraterrestrial value.

    I(el) = 0.7 ** (AM ** 0.678) with AM the Kasten-Young air mass.  Zenith gives
    0.70 (the atmospheric transmittance), 15 deg gives about 0.42.
    """
    if elev_deg <= 0.0:
        return 0.0
    am = 1.0 / (math.sin(math.radians(elev_deg))
                + 0.15 * (elev_deg + 3.885) ** -1.253)
    return (0.7 ** (am ** 0.678))


def beam_weight(elev_deg: float, kind: str = DEFAULT_WEIGHTING) -> float:
    if kind == "geometric":
        return 1.0
    if kind == "pilot":
        return max(0.0, math.sin(math.radians(elev_deg)))
    if kind == "clearsky":
        return direct_normal_rel(elev_deg)
    raise ValueError(f"unknown weighting {kind!r}; expected one of {WEIGHTINGS}")


# --------------------------------------------------------------------------- #
# canopy sample
# --------------------------------------------------------------------------- #
@dataclass
class Sample:
    params: geometry.Params
    tt: float
    organs: list
    tris: np.ndarray
    tri_organ: np.ndarray
    area: np.ndarray            # geometric area per organ, m2
    is_leaf: np.ndarray
    is_boll: np.ndarray
    z_centre: np.ndarray
    z_top: np.ndarray
    height: float
    ground: float

    @property
    def leaf_area(self) -> float:
        return float(self.area[self.is_leaf].sum())

    @property
    def lai(self) -> float:
        return self.leaf_area / self.ground if self.ground > 0 else float("nan")

    def centres(self) -> np.ndarray:
        return np.array([o.verts.mean(axis=0) for o in self.organs])


def build_sample(params: geometry.Params, tt: float) -> Sample:
    organs = geometry.build_canopy(params, tt)
    tris, tri_organ = geometry.to_triangles(organs)
    ta = 0.5 * np.linalg.norm(
        np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
    area = np.bincount(tri_organ, weights=ta, minlength=len(organs))
    return Sample(
        params=params, tt=tt, organs=organs, tris=tris, tri_organ=tri_organ,
        area=area,
        is_leaf=np.array([o.kind == "leaf" for o in organs]),
        is_boll=np.array([o.kind == "boll" for o in organs]),
        z_centre=np.array([o.verts[:, 2].mean() for o in organs]),
        z_top=np.array([o.verts[:, 2].max() for o in organs]),
        height=float(max(o.verts[:, 2].max() for o in organs)),
        ground=geometry.ground_area(params),
    )


# --------------------------------------------------------------------------- #
# one beam view
# --------------------------------------------------------------------------- #
def beam_area(sample: Sample, elev_deg: float, az_deg: float,
              res: int = 256, extent_m: float = 1.6) -> np.ndarray:
    """Per-organ projected area visible from the sun, m2 (parallel projection)."""
    ppm = res / extent_m
    centre = np.array([0.0, 0.0, sample.height * 0.5])
    cam = raster.beam_camera(centre, solar.sun_vector(elev_deg, az_deg))
    _, _, cov = raster.render_id(sample.tris, sample.tri_organ, cam,
                                 width=res, height=res, ortho=True, ppm=ppm)
    pix = np.zeros(len(sample.organs))
    n = min(len(cov), len(sample.organs))
    pix[:n] = cov[:n]
    return pix / (ppm * ppm)


# --------------------------------------------------------------------------- #
# dose over a sun path
# --------------------------------------------------------------------------- #
def dose(sample: Sample, path: list[solar.Sun], res: int = 256,
         extent_m: float = 1.6, weighting: str = DEFAULT_WEIGHTING,
         band_step: float = 0.10, low_elev: float = 30.0,
         keep_organs: bool = False) -> dict:
    """Integrate the beam over a sun path; returns metrics + per-organ dose."""
    if not path:
        raise ValueError("empty sun path")

    A = np.zeros((len(path), len(sample.organs)))
    for i, s in enumerate(path):
        if s.elev <= 0.0:
            continue
        A[i] = beam_area(sample, s.elev, s.az, res=res, extent_m=extent_m)
    dt = np.array([s.weight_h for s in path])
    elev = np.array([s.elev for s in path])

    out: dict = {"n_sun": len(path), "weighting": weighting}
    doses: dict[str, np.ndarray] = {}
    for kind in WEIGHTINGS:
        w = np.array([beam_weight(e, kind) for e in elev])
        doses[kind] = A.T @ (w * dt)          # per organ, energy-like

    d = doses[weighting]

    def per_area(mask, arr):
        a = float(sample.area[mask].sum())
        return float(arr[mask].sum()) / a if a > 0 else float("nan")

    leaf = sample.is_leaf
    boll = sample.is_boll
    out["leaf_area_m2"] = float(sample.area[leaf].sum())
    out["lai"] = sample.lai
    out["height_m"] = sample.height
    out["leaf_dose"] = float(d[leaf].sum())
    out["leaf_dose_per_m2"] = per_area(leaf, d)
    out["boll_dose_per_m2"] = per_area(boll, d) if boll.any() else float("nan")
    out["total_dose"] = float(d.sum())
    out["total_dose_per_m2"] = per_area(np.ones_like(leaf, bool), d)

    # share of the leaf/boll dose that arrives while the sun is low.
    # `low_sun_share` is kept as the leaf share for E2; E8's boll claim must
    # use the boll share (not the leaf share) because the two organs differ.
    w_low = np.array([beam_weight(e, weighting) if e < low_elev else 0.0 for e in elev])
    d_low = A.T @ (w_low * dt)
    out["low_elev_deg"] = low_elev

    def _low_share(mask: np.ndarray) -> float:
        denom = float(d[mask].sum())
        return float(d_low[mask].sum() / denom) if denom > 0 else float("nan")

    out["low_sun_share"] = _low_share(leaf)
    out["leaf_low_sun_share"] = out["low_sun_share"]
    out["boll_low_sun_share"] = _low_share(boll) if boll.any() else float("nan")

    # vertical profile (leaves only)
    out["bands"] = _bands(sample, d, band_step)

    # top/bottom decile ratio of per-area dose
    if leaf.sum() >= 10:
        edges = np.percentile(sample.z_centre[leaf], [10, 90])
        lo = leaf & (sample.z_centre <= edges[0])
        hi = leaf & (sample.z_centre >= edges[1])
        r_lo = per_area(lo, d)
        r_hi = per_area(hi, d)
        out["top_bottom_ratio"] = float(r_hi / r_lo) if r_lo > 0 else float("inf")
    else:
        out["top_bottom_ratio"] = float("nan")

    # sensitivity: the other weightings' headline numbers
    out["sensitivity"] = {
        kind: {"leaf_dose_per_m2": per_area(leaf, doses[kind]),
               "boll_dose_per_m2": per_area(boll, doses[kind]) if boll.any() else None}
        for kind in WEIGHTINGS if kind != weighting
    }
    out["sun_path"] = solar.path_summary(path)
    if keep_organs:
        out["organ_dose"] = [round(float(x), 6) for x in d]
    return out


def _bands(sample: Sample, d: np.ndarray, step: float) -> list[dict]:
    leaf = sample.is_leaf
    if not leaf.any():
        return []
    nb = max(1, int(math.ceil(float(sample.z_centre[leaf].max()) / step)))
    rows = []
    for b in range(nb):
        lo, hi = b * step, (b + 1) * step
        m = leaf & (sample.z_centre >= lo) & (sample.z_centre < hi)
        a = float(sample.area[m].sum())
        if a <= 1e-9:
            continue
        rows.append({
            "z_lo": round(lo, 3), "z_hi": round(hi, 3),
            "leaf_area_m2": round(a, 5),
            "dose": round(float(d[m].sum()), 5),
            "dose_per_m2": round(float(d[m].sum()) / a, 5),
        })
    return rows


def snapshot(sample: Sample, elevations: list[float], az_deg: float,
             res: int = 256, extent_m: float = 1.6, band_step: float = 0.10) -> list[dict]:
    """Single-sun view: per-band fraction of leaf area that the beam reaches.

    The denominator is the band's geometric leaf area and the numerator is the
    beam-visible projected area, so the number is "how much of this band's leaf
    area is in the beam" (<= cos of the mean incidence, i.e. <= 1).
    """
    rows = []
    for el in elevations:
        a = beam_area(sample, el, az_deg, res=res, extent_m=extent_m)
        bands = []
        nb = max(1, int(math.ceil(float(sample.z_centre[sample.is_leaf].max()) / band_step)))
        for b in range(nb):
            lo, hi = b * band_step, (b + 1) * band_step
            m = sample.is_leaf & (sample.z_centre >= lo) & (sample.z_centre < hi)
            zone = float(sample.area[m].sum())
            if zone <= 1e-9:
                continue
            bands.append({"z_lo": round(lo, 3), "z_hi": round(hi, 3),
                          "leaf_area_m2": round(zone, 5),
                          "lit_area_m2": round(float(a[m].sum()), 5),
                          "frac": round(float(a[m].sum()) / zone, 4)})
        rows.append({"elev": el, "az": az_deg,
                     "leaf_lit_frac": round(float(a[sample.is_leaf].sum())
                                            / max(sample.leaf_area, 1e-9), 4),
                     "bands": bands})
    return rows
