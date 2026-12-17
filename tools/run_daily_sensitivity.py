"""Review-3 #46: time-step sensitivity and 30 September low-sun stress.

Uses the same 288 px raster framing and 1024 px Cycles reference as the main
daily benchmark.  For each (date, step) in the sweep it integrates the full sun
path and records daily exposure error and low-visible boll miss rate.

    python tools/run_daily_sensitivity.py

Writes `results/daily_sens/sensitivity.json`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, scene, solar, validate
from tools.run_daily_benchmark import hardware, render_path, sun_tag

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "daily_sensitivity.yaml"
OUT = ROOT / "results" / "daily_sens" / "sensitivity.json"
WORK = ROOT / "out" / "daily_sens"


def main() -> int:
    cfg = config.load_experiment(CFG)
    res = int(cfg["beam"]["res"])
    extent = float(cfg["beam"]["extent_m"])
    weighting = str(cfg["extra"].get("weighting", budget.DEFAULT_WEIGHTING))
    ref_res = int(min(cfg["extra"].get("reference_res", [1024])))

    payload = experiments.envelope("daily_sens", cfg)
    payload.update({
        "experiment": "daily_sens",
        "hardware": hardware(),
        "sweep": [],
        "cases": [],
        "rows": [],
    })

    for item in cfg["extra"]["sweep"]:
        date = str(item["date"])
        step = float(item["step_min"])
        path = solar.sun_path(date, cfg["site"], step_min=step)
        weights = np.array([budget.beam_weight(s.elev, weighting) * s.weight_h
                            for s in path])
        sweep_row = {"date": date, "step_min": step,
                     "sun_path": solar.path_summary(path), "cases": []}
        for case in cfg["cases"]:
            case_id = case["id"]
            t0 = time.perf_counter()
            sample = budget.build_sample(case["params"], cfg["tt"])
            scene_dir = WORK / "scene" / f"{case_id}_{date}_{int(step)}"
            scene.export_case(case["params"], cfg["tt"], scene_dir,
                              site=cfg["site"], date=date, poses=False)
            scene_s = time.perf_counter() - t0

            A_r = np.zeros((len(path), len(sample.organs)))
            for i, s in enumerate(path):
                A_r[i] = budget.beam_area(sample, s.elev, s.az, res=res,
                                          extent_m=extent)
            out_dir = WORK / "id" / f"{case_id}_{date}_{int(step)}"
            timing, wall = render_path(scene_dir, out_dir, path, ref_res, extent)
            A_ref = np.zeros((len(path), len(sample.organs)))
            for i, s in enumerate(path):
                A_ref[i] = validate.organ_areas(out_dir / (sun_tag(s) + ".png"),
                                                extent, len(sample.organs))
            D_r = A_r.T @ weights
            D_ref = A_ref.T @ weights
            px = (extent / ref_res) ** 2
            min_dose = 4.0 * px * float(weights.sum())
            m = validate.metrics(D_r, D_ref, min_area=min_dose)
            boll = sample.is_boll
            pos = boll & (D_ref > 0)
            dec = float(np.percentile(D_ref[pos], 10))
            low = pos & (D_ref <= dec)
            low_zero = (D_r <= 0) & low
            low_half = (D_r < 0.5 * D_ref) & low
            row = {
                "case": f"{case_id}_{date}_{int(step)}",
                "case_id": case_id,
                "date": date,
                "step_min": step,
                "n_suns": len(path),
                "wape": m["wape"],
                "total_ratio": m["total_ratio"],
                "median_rel": m["median_rel"],
                "p95_rel": m["p95_rel"],
                "boll_lowvis_decile_n": int(low.sum()),
                "boll_lowvis_decile_zero_miss_rate": round(
                    float(low_zero.sum() / max(low.sum(), 1)), 4),
                "boll_lowvis_decile_half_miss_rate": round(
                    float(low_half.sum() / max(low.sum(), 1)), 4),
                "ref_daily_total_m2h": round(float(D_ref.sum()), 4),
                "raster_daily_total_m2h": round(float(D_r.sum()), 4),
                "scene_build_s": round(scene_s, 4),
                "reference_wall_s": timing["wall_s"],
            }
            payload["rows"].append(row)
            sweep_row["cases"].append(row)
            print(f"{date} step={step:4.0f} {case_id:8s} suns={len(path):3d} "
                  f"wape={m['wape']:.4f} ratio={m['total_ratio']:.4f} "
                  f"lowvis_miss={row['boll_lowvis_decile_zero_miss_rate']:.3f}",
                  flush=True)
        payload["sweep"].append(sweep_row)

    payload["summary"] = {
        "n_sweep_cases": len(payload["rows"]),
        "dates": sorted({r["date"] for r in payload["rows"]}),
        "steps_min": sorted({r["step_min"] for r in payload["rows"]}),
        "max_wape": max(r["wape"] for r in payload["rows"]),
    }

    out = Path(OUT)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
