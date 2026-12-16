"""The three pre-registered experiments (E1-E3) and the result envelope.

Every result file carries its provenance (git commit, config sha, package
version) because a number without provenance cannot go into a paper -- the KDD
lesson: `numbers/` may only be rebuilt from artefacts that name their source.

Rows are flat: one dict per (case[, date]) with scalar values only.  That makes
`tools/build_numbers.py` a pure flatten-and-format step, with no bespoke parsing
per experiment.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import numpy as np

from . import __version__, budget, solar

REPO = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------- #
# envelope
# --------------------------------------------------------------------------- #
def git_hash() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def sha256_of(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def envelope(experiment: str, cfg: dict) -> dict:
    return {
        "schema": 1,
        "experiment": experiment,
        "package_version": __version__,
        "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git": git_hash(),
        "config": cfg["source"],
        "config_sha": sha256_of(cfg["source"]),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "site": {"name": cfg["site"].name, "lat": cfg["site"].lat,
                 "lon": cfg["site"].lon, "tz": cfg["site"].tz,
                 "row_bearing_deg": cfg["site"].row_bearing_deg},
        "tt": cfg["tt"],
        "beam": cfg["beam"],
        "canopy": _params_dict(cfg["base"]),
        "cases": [],
        "rows": [],
    }


def _params_dict(p) -> dict:
    """Provenance block: every parameter that changes the geometry is recorded."""
    return {k: getattr(p, k) for k in
            ("density", "topping_node", "defoliation", "seed", "n_rows", "n_per_row",
             "branch_len", "internode_len", "leaf_len")}


def write_result(path: str | Path, payload: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")
    return path


def _ratio(num: float, den: float) -> float | None:
    """Top/bottom ratio, or None when the denominator is numerically absent.

    A defoliated canopy can have no leaves left in the lowest band; a ratio of
    3e8 would be a division artefact, not a finding, so it must be null.
    """
    return round(num / den, 2) if den > 1e-4 else None


# --------------------------------------------------------------------------- #
# E1: one canopy, several suns -- does the vertical order flip?
# --------------------------------------------------------------------------- #
def run_e1(cfg: dict) -> dict:
    res = envelope("e1", cfg)
    suns = [float(x) for x in cfg["extra"]["suns"]]
    az = float(cfg["extra"].get("az", 135.0))
    for case in cfg["cases"]:
        sample = budget.build_sample(case["params"], cfg["tt"])
        snaps = budget.snapshot(sample, suns, az, res=cfg["beam"]["res"],
                                extent_m=cfg["beam"]["extent_m"])
        top = {s["elev"]: s["bands"][-1]["frac"] for s in snaps if s["bands"]}
        bot = {s["elev"]: s["bands"][0]["frac"] for s in snaps if s["bands"]}
        e_hi, e_lo = max(suns), min(suns)
        row = {
            "case": case["id"],
            "lai": round(sample.lai, 3),
            "height_m": round(sample.height, 3),
            "bottom_band": f"{snaps[0]['bands'][0]['z_lo']:.1f}-{snaps[0]['bands'][0]['z_hi']:.1f}",
            "top_band": f"{snaps[0]['bands'][-1]['z_lo']:.1f}-{snaps[0]['bands'][-1]['z_hi']:.1f}",
            "top_frac_hi": round(top[e_hi], 4),
            "top_frac_lo": round(top[e_lo], 4),
            "bottom_frac_hi": round(bot[e_hi], 4),
            "bottom_frac_lo": round(bot[e_lo], 4),
            "ratio_hi": _ratio(top[e_hi], bot[e_hi]),
            "ratio_lo": _ratio(top[e_lo], bot[e_lo]),
            "lit_frac_hi": next(s["leaf_lit_frac"] for s in snaps if s["elev"] == e_hi),
            "lit_frac_lo": next(s["leaf_lit_frac"] for s in snaps if s["elev"] == e_lo),
        }
        res["rows"].append(row)
        res["cases"].append({"id": case["id"], "canopy": _params_dict(case["params"]),
                             "lai": row["lai"], "height_m": row["height_m"],
                             "sun_az": az, "suns": snaps})
    return res


# --------------------------------------------------------------------------- #
# E2: the same canopies over a season (sun path per date)
# --------------------------------------------------------------------------- #
def run_e2(cfg: dict) -> dict:
    res = envelope("e2", cfg)
    dates = [str(d) for d in cfg["extra"]["dates"]]
    step = float(cfg["extra"].get("step_min", 15.0))
    weighting = str(cfg["extra"].get("weighting", budget.DEFAULT_WEIGHTING))

    for case in cfg["cases"]:
        sample = budget.build_sample(case["params"], cfg["tt"])
        per_date = []
        for date in dates:
            path = solar.sun_path(date, cfg["site"], step_min=step)
            m = budget.dose(sample, path, res=cfg["beam"]["res"],
                            extent_m=cfg["beam"]["extent_m"], weighting=weighting)
            row = {
                "case": case["id"], "date": date,
                "max_elev": m["sun_path"]["max_elev"],
                "daylight_h": m["sun_path"]["daylight_h"],
                "leaf_dose_per_m2": round(m["leaf_dose_per_m2"], 4),
                "boll_dose_per_m2": round(m["boll_dose_per_m2"], 4),
                "low_sun_share": round(m["low_sun_share"], 4),
                "top_bottom_ratio": round(m["top_bottom_ratio"], 2),
                "total_dose": round(m["total_dose"], 3),
            }
            res["rows"].append(row)
            per_date.append({"date": date, "metrics": m})
        res["cases"].append({"id": case["id"], "canopy": _params_dict(case["params"]),
                             "lai": round(sample.lai, 3), "dates": per_date})
    return res


# --------------------------------------------------------------------------- #
# E3: management grid at one date
# --------------------------------------------------------------------------- #
def run_e3(cfg: dict) -> dict:
    res = envelope("e3", cfg)
    date = str(cfg["extra"]["date"])
    step = float(cfg["extra"].get("step_min", 15.0))
    weighting = str(cfg["extra"].get("weighting", budget.DEFAULT_WEIGHTING))
    path = solar.sun_path(date, cfg["site"], step_min=step)
    res["date"] = date

    for case in cfg["cases"]:
        sample = budget.build_sample(case["params"], cfg["tt"])
        m = budget.dose(sample, path, res=cfg["beam"]["res"],
                        extent_m=cfg["beam"]["extent_m"], weighting=weighting)
        row = {
            "case": case["id"],
            "defoliation": case["params"].defoliation,
            "topping_node": case["params"].topping_node,
            "density": case["params"].density,
            "leaf_area_m2": round(m["leaf_area_m2"], 3),
            "lai": round(m["lai"], 3),
            "leaf_dose_per_m2": round(m["leaf_dose_per_m2"], 4),
            "boll_dose_per_m2": round(m["boll_dose_per_m2"], 4),
            "total_dose": round(m["total_dose"], 3),
            "low_sun_share": round(m["low_sun_share"], 4),
            "top_bottom_ratio": round(m["top_bottom_ratio"], 2),
        }
        res["rows"].append(row)
        res["cases"].append({"id": case["id"], "canopy": _params_dict(case["params"]),
                             "metrics": m, "sun_path": solar.path_summary(path)})
    return res
