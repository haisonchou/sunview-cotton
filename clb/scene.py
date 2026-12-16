"""Export a canopy (and optionally its organ-level dose) for Blender.

The OBJ, the per-organ metadata and the camera list are written together so that
a Cycles render and the numpy ID buffer describe *the same geometry under the same
camera*.  The hero figure ("light X-ray") depends on that alignment: the glow of
an organ and the pixel mask of that organ must come from one source of truth.

Typical use:

    python -m clb export --config configs/e2_season.yaml --case base \
        --date 2024-06-30 --dose --out out/scene_base

then

    blender -b -P ../blender/render_rgb.py -- --scene out/scene_base ...
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import budget, geometry, raster, solar

MATERIALS = [
    ("bark", (0.36, 0.27, 0.18)),
    ("leaf", (0.22, 0.42, 0.15)),
    ("square", (0.28, 0.42, 0.18)),
    ("flower", (0.82, 0.76, 0.18)),
    ("boll_green", (0.34, 0.50, 0.24)),
    ("boll_open", (0.93, 0.92, 0.87)),
]

MATKEY = {
    ("stem", -1): "bark", ("branch", -1): "bark",
    ("leaf", -1): "leaf",
    ("boll", 0): "square", ("boll", 1): "flower",
    ("boll", 2): "boll_green", ("boll", 3): "boll_open",
}


def write_obj(organs, path_obj: Path, path_mtl: Path) -> None:
    mtl = []
    for name, rgb in MATERIALS:
        mtl += [f"newmtl {name}", f"Kd {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f}",
                "Ka 0.1 0.1 0.1", "Ks 0.05 0.05 0.05", "Ns 8", "illum 2", ""]
    path_mtl.write_text("\n".join(mtl), encoding="utf-8")

    offset = 1
    lines = [f"mtllib {path_mtl.name}"]
    for i, o in enumerate(organs):
        mat = MATKEY.get((o.kind, o.stage if o.kind == "boll" else -1), "leaf")
        lines.append(f"o organ_{i:05d}")
        lines.append(f"g usemtl {mat}")
        for v in o.verts:
            lines.append(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}")
        for face in o.faces:
            lines.append("f " + " ".join(str(offset + k) for k in face))
        offset += len(o.verts)
    path_obj.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_organs(organs, path: Path, meta: dict | None = None, dose=None) -> None:
    rows = []
    for i, o in enumerate(organs):
        row = dict(index=i, kind=o.kind, plant=int(o.plant), stage=int(o.stage),
                   tt=round(float(o.tt_birth), 2), area=round(float(o.area), 6),
                   z=round(float(o.verts[:, 2].mean()), 4))
        if dose is not None:
            row["dose"] = round(float(dose[i]), 6)
        rows.append(row)
    path.write_text(json.dumps({"organs": rows, "meta": meta or {}}, indent=1),
                    encoding="utf-8", newline="\n")


def pose_list(height: float, azimuths=(0, 45, 90, 135), elevations=(90, 60, 45, 30, 15),
              dists=(1.2, 2.0), fov=45.0, res=512) -> list[dict]:
    target = np.array([0.0, 0.0, height * 0.55])
    cams = raster.pose_grid(list(azimuths), list(elevations), list(dists), target)
    return [dict(i=i, pos=c.pos.tolist(), target=c.target.tolist(),
                 fov_y_deg=fov, res=res) for i, c in enumerate(cams)]


def export_case(params: geometry.Params, tt: float, out_dir: str | Path,
                site: solar.Site | None = None, date: str | None = None,
                with_dose: bool = False, beam: dict | None = None,
                poses: bool = True) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    beam = beam or {"res": 256, "extent_m": 1.6}

    organs = geometry.build_canopy(params, tt)
    write_obj(organs, out / "scene.obj", out / "scene.mtl")

    dose = None
    meta = {"tt": tt, "density": params.density, "topping_node": params.topping_node,
            "defoliation": params.defoliation, "seed": params.seed,
            "height": geometry.canopy_height(organs)}
    if with_dose:
        if site is None or date is None:
            raise ValueError("--dose needs a site and a date")
        sample = budget.build_sample(params, tt)
        path = solar.sun_path(date, site)
        m = budget.dose(sample, path, res=beam["res"], extent_m=beam["extent_m"],
                        keep_organs=True)
        dose = np.array(m["organ_dose"])
        meta["dose_date"] = date
        meta["weighting"] = m["weighting"]
        meta["dose_units"] = "relative energy (clearsky beam, zenith = 1)"
        (out / "dose_metrics.json").write_text(json.dumps(m, indent=1), encoding="utf-8",
                                                newline="\n")

    write_organs(organs, out / "organs.json", meta=meta, dose=dose)
    if poses:
        pl = pose_list(geometry.canopy_height(organs))
        (out / "poses.json").write_text(json.dumps(pl, indent=1), encoding="utf-8", newline="\n")
    return out
