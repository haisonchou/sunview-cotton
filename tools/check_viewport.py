"""Audit the orthographic viewport against every sun position of a day.

For each canopy case we project all vertices into the sun-view camera frame and
record the largest |u|, |v| and the remaining margin to the square viewport.
A positive margin means no organ is numerically cropped by the raster window.

    python tools/check_viewport.py --config configs/e3_management.yaml \
        --out results/viewport/viewport.json

Also audits the fixed-azimuth E1 snapshot (four solar elevations).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, raster, solar

ROOT = Path(__file__).resolve().parents[1]


def projected_extent(sample, elev: float, az: float) -> tuple[float, float]:
    centre = np.array([0.0, 0.0, sample.height * 0.5])
    cam = raster.beam_camera(centre, solar.sun_vector(elev, az))
    R, t = raster.look_at(cam)
    xyz = sample.tris.reshape(-1, 3)
    u = xyz @ R[0] + t[0]
    v = xyz @ R[1] + t[1]
    return float(np.abs(u).max()), float(np.abs(v).max())


def audit_case(case, cfg, suns, date: str, step: float, label: str) -> dict:
    sample = budget.build_sample(case["params"], cfg["tt"])
    half = float(cfg["beam"]["extent_m"]) / 2.0
    rows = []
    for s in suns:
        mu, mv = projected_extent(sample, s.elev, s.az)
        rows.append({
            "hour": s.hour, "elev": round(s.elev, 2), "az": round(s.az, 2),
            "max_abs_u_m": round(mu, 4), "max_abs_v_m": round(mv, 4),
            "margin_m": round(half - max(mu, mv), 4),
        })
    worst = max(rows, key=lambda r: max(r["max_abs_u_m"], r["max_abs_v_m"]))
    clipped = [r for r in rows if r["margin_m"] < 0]
    return {
        "id": case["id"],
        "label": label,
        "date": date,
        "n_suns": len(rows),
        "extent_m": 2 * half,
        "viewport_half_m": half,
        "max_abs_u_m": worst["max_abs_u_m"],
        "max_abs_v_m": worst["max_abs_v_m"],
        "min_margin_m": min(r["margin_m"] for r in rows),
        "n_clipped_positions": len(clipped),
        "worst_sun": {k: worst[k] for k in ("hour", "elev", "az")},
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/e3_management.yaml")
    ap.add_argument("--e1-config", default="configs/e1_snapshot.yaml")
    ap.add_argument("--out", default=str(ROOT / "results" / "viewport" / "viewport.json"))
    args = ap.parse_args()

    cfg = config.load_experiment(args.config)
    date = str(cfg["extra"].get("date", "2024-07-30"))
    step = float(cfg["extra"].get("step_min", 15.0))
    suns = solar.sun_path(date, cfg["site"], step_min=step)

    payload = experiments.envelope("viewport", cfg)
    payload.update({
        "experiment": "viewport",
        "date": date,
        "step_min": step,
        "sun_path": solar.path_summary(suns),
        "cases": [],
        "summary": {},
    })
    payload["beam"] = cfg["beam"]

    for case in cfg["cases"]:
        payload["cases"].append(audit_case(case, cfg, suns, date, step, "main/E3"))

    e1 = config.load_experiment(args.e1_config)
    e1_suns = []
    e1_az = float(e1["extra"].get("az", 135.0))
    for elev in [float(x) for x in e1["extra"]["suns"]]:
        e1_suns.append(solar.Sun(hour=0.0, elev=elev, az=e1_az, weight_h=1.0))
    for case in e1["cases"]:
        payload["cases"].append(audit_case(case, e1, e1_suns, "2024-06-30", 0.0,
                                           "E1 fixed azimuth"))

    payload["summary"] = {
        "n_cases": len(payload["cases"]),
        "n_clipped_cases": sum(1 for c in payload["cases"] if c["n_clipped_positions"]),
        "min_margin_m": min(c["min_margin_m"] for c in payload["cases"]),
        "max_abs_u_m": max(c["max_abs_u_m"] for c in payload["cases"]),
        "max_abs_v_m": max(c["max_abs_v_m"] for c in payload["cases"]),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(ROOT)}")
    for c in payload["cases"]:
        print(f"{c['id']:10s} {c['label']:16s} margin={c['min_margin_m']:+.4f} m "
              f"max|u|={c['max_abs_u_m']:.4f} max|v|={c['max_abs_v_m']:.4f} "
              f"clipped={c['n_clipped_positions']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
