"""E9: rasterisation speed and accuracy against a ray-traced visibility reference.

One base canopy, a few sun directions, and several raster resolutions.  The
reference is a high-resolution Cycles object-ID image (one sample, no bounces,
same geometry and framing); the raster side reuses `budget.beam_area`.

This is the speed--accuracy experiment requested by the ICME mock review.  It is
deliberately separate from E5: E5 reports organ-area agreement at one resolution,
whereas E9 measures how resolution changes time, area error and small-organ error.

    python tools/run_e9_speed.py --ref-res 1024 --resolutions 64,96,128,192,256,384,512
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, scene, validate

ROOT = Path(__file__).resolve().parents[1]
BLENDER = (os.environ.get("BLENDER") or shutil.which("blender")
           or r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
CFG = ROOT / "configs" / "e5_validate.yaml"
OUT = ROOT / "results" / "e9" / "e9.json"
WORK = ROOT / "out" / "e9"


def render_id(scene_dir: Path, out_dir: Path, sun: float, az: float,
              res: int, extent: float) -> tuple[Path, float]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [BLENDER, "-b", "-P", str(ROOT / "blender" / "render_id.py"), "--",
           "--scene", str(scene_dir), "--out", str(out_dir),
           "--sun", str(sun), "--azimuth", str(az),
           "--res", str(res), "--extent", str(extent)]
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elapsed = time.perf_counter() - t0
    tag = f"id_s{sun:04.1f}_a{az:05.1f}"
    return out_dir / f"{tag}.png", elapsed


def hardware() -> dict:
    gpu = []
    try:
        cp = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=15)
        gpu = [line.strip() for line in cp.stdout.splitlines() if line.strip()]
    except Exception:
        pass
    blender_version = ""
    try:
        cp = subprocess.run([BLENDER, "--version"], capture_output=True, text=True,
                            timeout=15)
        blender_version = (cp.stdout or cp.stderr).splitlines()[0].strip()
    except Exception:
        pass
    return {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "gpus": gpu,
        "blender": blender_version,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-res", type=int, default=1024)
    ap.add_argument("--resolutions", default="64,96,128,192,256,384,512")
    ap.add_argument("--suns", default="69,29,15")
    ap.add_argument("--az", type=float, default=135.0)
    ap.add_argument("--date", default="2024-06-30")
    ap.add_argument("--repeat", type=int, default=3,
                    help="raster repeats per resolution/sun; median is reported")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    cfg = config.load_experiment(CFG)
    case = next(c for c in cfg["cases"] if c["id"] == "base")
    extent = float(cfg["beam"]["extent_m"])
    resolutions = [int(x) for x in args.resolutions.split(",")]
    suns = [float(x) for x in args.suns.split(",")]

    payload = experiments.envelope("e9", cfg)
    payload.update({
        "experiment": "e9",
        "reference": {
            "renderer": "Cycles 1 spp, ortho, object-ID image (blender/render_id.py)",
            "res": args.ref_res,
            "extent_m": extent,
            "include_scene_load": True,
        },
        "hardware": hardware(),
        "date": args.date,
        "az": args.az,
        "suns": suns,
        "resolutions": resolutions,
        "repeat": args.repeat,
        "rows": [],
    })
    payload["beam"] = {"ref_res": args.ref_res, "extent_m": extent}
    payload["metrics"] = {
        "min_area_rule": "max(raster,ref) >= 4 raster pixels",
        "relative_error": "abs(ref-ours)/max(ref,ours,1e-12)",
        "wape": "sum(abs(ref-ours))/sum(ref)",
        "quantile_scope": "organs with max(raster,ref) >= 4 raster pixels",
    }

    scene_dir = WORK / "scene" / "base"
    t0 = time.perf_counter()
    scene.export_case(case["params"], cfg["tt"], scene_dir, site=cfg["site"],
                      date=args.date, poses=False)
    payload["timing"] = {"scene_export_s": round(time.perf_counter() - t0, 4)}

    t0 = time.perf_counter()
    sample = budget.build_sample(case["params"], cfg["tt"])
    payload["timing"]["sample_build_s"] = round(time.perf_counter() - t0, 4)

    rows = []
    for sun in suns:
        ref_png, ref_time = render_id(scene_dir, WORK / "id" / "base", sun,
                                      args.az, args.ref_res, extent)
        ref = validate.organ_areas(ref_png, extent, len(sample.organs))
        for res in resolutions:
            px_area = (extent / res) ** 2
            times = []
            ours = None
            for _ in range(max(1, args.repeat)):
                t0 = time.perf_counter()
                ours = budget.beam_area(sample, sun, args.az, res=res, extent_m=extent)
                times.append(time.perf_counter() - t0)
            ours = np.asarray(ours, float)
            ref = np.asarray(ref, float)
            min_area = 4.0 * px_area
            m = validate.metrics(ours, ref, min_area=min_area)

            small = (ref > 0) & (ours > 0) & (ours < min_area)
            rel_small = np.abs(ref[small] - ours[small]) / np.maximum(ours[small], 1e-12)
            zero = (ref > 0) & (ours <= 0)
            rows.append({
                "case": "base",
                "sun": sun,
                "raster_res": res,
                "raster_time_s": round(statistics.median(times), 4),
                "reference_time_s": round(ref_time, 4),
                "n_organs_all": m["n_organs_all"],
                "n_organs_used": m["n_organs"],
                "n_below_min_area": m.get("n_below_min_area"),
                "n_zero_ref": m.get("n_zero_ref"),
                "n_zero_raster": m.get("n_zero_ours"),
                "total_ratio": m["total_ratio"],
                "wape": m["wape"],
                "median_rel": m["median_rel"],
                "p95_rel": m["p95_rel"],
                "spearman": m["spearman"],
                "small_organs": int(small.sum()),
                "small_median_rel": round(float(np.median(rel_small)), 4) if len(rel_small) else None,
                "small_p95_rel": round(float(np.percentile(rel_small, 95)), 4) if len(rel_small) else None,
                "zero_px_organs": int(zero.sum()),
                "zero_px_ref_area_share": round(
                    float(ref[zero].sum() / max(ref.sum(), 1e-12)), 4),
            })
            print(f"{sun:4.0f}  res={res:4d}  t={statistics.median(times):7.3f}s  "
                  f"ratio={m['total_ratio']:.3f}  wape={m['wape']:.3f}  "
                  f"median={m['median_rel']:.3f}  small={len(rel_small)}", flush=True)

    payload["rows"] = rows

    # Summary by resolution: mean time over suns, max errors over suns.
    summary = {}
    for res in resolutions:
        rs = [r for r in rows if r["raster_res"] == res]
        summary[f"res{res}_time_s"] = round(statistics.mean(r["raster_time_s"] for r in rs), 4)
        summary[f"res{res}_wape_max"] = round(max(r["wape"] for r in rs), 4)
        summary[f"res{res}_median_max"] = round(max(r["median_rel"] for r in rs), 4)
    summary["ref_res"] = args.ref_res
    summary["n_suns"] = len(suns)
    summary["reference_time_s_mean"] = round(
        statistics.mean(r["reference_time_s"] for r in rows), 4)
    payload["summary"] = summary

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"-> {out.relative_to(ROOT)}  ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
