"""R1 daily-integral benchmark: rasteriser vs a Cycles first-hit reference.

For 2024-07-30 we integrate the same 15-minute sun path for the intact canopy
and the 60%-defoliated canopy.  The raster side runs `budget.beam_area` at
several resolutions; the reference side renders one object-ID image per solar
position in a single Blender process (one scene load), then decodes per-organ
areas and applies the same irradiance/time weights.

Timing is reported in three parts:
  * first process startup + Blender scene import/material setup,
  * marginal per-sun render time (inside the batch),
  * raster per-sun and whole-day time (sample build and scene export separate).
No cross-boundary speed ratio is computed here.

    python tools/run_daily_benchmark.py

Writes `results/daily/daily.json`.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, scene, solar, validate

ROOT = Path(__file__).resolve().parents[1]
BLENDER = (os.environ.get("BLENDER") or shutil.which("blender")
           or r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
CFG = ROOT / "configs" / "daily_benchmark.yaml"
OUT = ROOT / "results" / "daily" / "daily.json"
WORK = ROOT / "out" / "daily"


def pin_affinity() -> list[int] | None:
    """Optional timing control: CLB_CPU_AFFINITY='0-11' pins the process (and children)."""
    raw = os.environ.get("CLB_CPU_AFFINITY", "").strip()
    if not raw:
        return None
    try:
        import psutil
        cpus = []
        for part in raw.split(","):
            if "-" in part:
                lo, hi = part.split("-", 1)
                cpus.extend(range(int(lo), int(hi) + 1))
            else:
                cpus.append(int(part))
        psutil.Process().cpu_affinity(cpus)
        return psutil.Process().cpu_affinity()
    except Exception:
        return None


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
    try:
        import psutil
        affinity = psutil.Process().cpu_affinity()
    except Exception:
        affinity = None
    return {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "cpu_affinity": affinity,
        "gpus": gpu,
        "blender": blender_version,
    }


def sun_tag(s: solar.Sun) -> str:
    return f"id_s{s.elev:04.1f}_a{s.az:05.1f}"


def render_path(scene_dir: Path, out_dir: Path, path: list[solar.Sun],
                res: int, extent: float) -> tuple[dict, float]:
    """Render the whole sun path in one Blender process; return timing."""
    out_dir.mkdir(parents=True, exist_ok=True)
    poses = ",".join(f"{s.elev:.6f}:{s.az:.6f}" for s in path)
    cmd = [BLENDER, "-b", "-P", str(ROOT / "blender" / "render_id.py"), "--",
           "--scene", str(scene_dir), "--out", str(out_dir),
           "--poses", poses, "--res", str(res), "--extent", str(extent)]
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    wall = time.perf_counter() - t0
    timing_path = out_dir / "timing.json"
    timing = json.loads(timing_path.read_text(encoding="utf-8"))
    return timing | {"wall_s": round(wall, 4), "n_suns": len(path)}, wall


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(CFG))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--resolutions", default=None,
                    help="override config resolutions, e.g. 128,256,512")
    ap.add_argument("--references", default=None,
                    help="override config reference resolutions, e.g. 1024,2048")
    ap.add_argument("--no-reference", action="store_true",
                    help="development shortcut: run only the raster side")
    ap.add_argument("--raster-repeat", type=int, default=3,
                    help="independent whole-day raster repeats per resolution")
    ap.add_argument("--reference-repeat", type=int, default=3,
                    help="independent Blender batch repeats per reference resolution")
    args = ap.parse_args()

    cfg = config.load_experiment(args.config)
    experiment = str(cfg["extra"].get("experiment_id", "daily"))
    date = str(cfg["extra"].get("date", "2024-07-30"))
    step = float(cfg["extra"].get("step_min", 15.0))
    weighting = str(cfg["extra"].get("weighting", budget.DEFAULT_WEIGHTING))
    extent = float(cfg["beam"]["extent_m"])
    res_raw = args.resolutions or cfg["extra"].get("resolutions") or [128, 192, 256, 288, 384, 512]
    ref_raw = args.references or cfg["extra"].get("reference_res") or [1024, 2048]
    resolutions = [int(x) for x in (res_raw.split(",") if isinstance(res_raw, str) else res_raw)]
    refs = [int(x) for x in (ref_raw.split(",") if isinstance(ref_raw, str) else ref_raw)]

    affinity = pin_affinity()
    path = solar.sun_path(date, cfg["site"], step_min=step)
    weights = np.array([budget.beam_weight(s.elev, weighting) * s.weight_h
                        for s in path])
    work = WORK / date

    payload = experiments.envelope(experiment, cfg)
    payload.update({
        "experiment": experiment,
        "date": date,
        "step_min": step,
        "weighting": weighting,
        "sun_path": solar.path_summary(path),
        "resolutions": resolutions,
        "reference_res": refs,
        "hardware": hardware(),
        "metrics_definition": {
            "wape": "sum(abs(ref-ours))/sum(ref), all organs",
            "total_ratio": "sum(ref)/sum(ours)",
            "relative_error": "abs(ref-ours)/max(ref,ours,1e-12)",
            "quantile_scope": "organs with max(ref,ours) >= min_daily_dose",
            "min_daily_dose": "4 reference pixels * sum(clearsky weight * dt)",
            "zero_rule": "zero on either side counts as a 100% relative difference",
        },
        "cases": [],
        "rows": [],
        "summary": {},
    })

    for case in cfg["cases"]:
        case_id = case["id"]
        t0 = time.perf_counter()
        sample = budget.build_sample(case["params"], cfg["tt"])
        sample_build_s = time.perf_counter() - t0
        scene_dir = work / "scene" / case_id
        t0 = time.perf_counter()
        scene.export_case(case["params"], cfg["tt"], scene_dir, site=cfg["site"],
                          date=date, poses=False)
        scene_export_s = time.perf_counter() - t0

        case_row = {
            "id": case_id,
            "params": experiments._params_dict(case["params"]),
            "n_suns": len(path),
            "n_organs": len(sample.organs),
            "n_bolls": int(sample.is_boll.sum()),
            "sample_build_s": round(sample_build_s, 4),
            "scene_export_s": round(scene_export_s, 4),
            "raster": {},
            "reference": {},
        }

        raster_areas = {}
        for res in resolutions:
            repeat_totals = []
            last_A = None
            last_times = None
            for _ in range(max(1, args.raster_repeat)):
                times = []
                A = np.zeros((len(path), len(sample.organs)))
                for i, s in enumerate(path):
                    t0 = time.perf_counter()
                    A[i] = budget.beam_area(sample, s.elev, s.az, res=res,
                                            extent_m=extent)
                    times.append(time.perf_counter() - t0)
                repeat_totals.append(float(sum(times)))
                last_A, last_times = A, times
            A = last_A
            times = last_times
            raster_areas[res] = A
            D = A.T @ weights
            case_row["raster"][str(res)] = {
                "res": res,
                "repeat": max(1, args.raster_repeat),
                "repeat_total_s": [round(x, 4) for x in repeat_totals],
                "per_sun_s": [round(float(x), 4) for x in times],
                "total_s": round(float(np.median(repeat_totals)), 4),
                "mean_s": round(float(np.mean(last_times)), 4),
                "median_s": round(float(np.median(last_times)), 4),
                "daily_total_m2h": round(float(D.sum()), 4),
                "boll_dose_m2h": [round(float(x), 8) for x in D[sample.is_boll]],
                "organ_dose_m2h": [round(float(x), 8) for x in D],
            }
            print(f"{case_id} raster res={res:4d}  median_total={np.median(repeat_totals):7.2f}s "
                  f"repeats={[round(x, 2) for x in repeat_totals]}  "
                  f"boll={D[sample.is_boll].sum() / max(sample.area[sample.is_boll].sum(), 1e-12):.4f} h",
                  flush=True)

        ref_areas = {}
        for ref_res in refs:
            if args.no_reference:
                continue
            out_dir = work / "id" / case_id / f"r{ref_res}"
            walls, render_totals, startups, timings = [], [], [], []
            for _ in range(max(1, args.reference_repeat)):
                timing, wall = render_path(scene_dir, out_dir, path, ref_res, extent)
                timings.append(timing)
                rt = float(timing.get("render_total_s", 0.0))
                walls.append(float(timing["wall_s"]))
                render_totals.append(rt)
                startups.append(float(timing["wall_s"]) - rt)
            A = np.zeros((len(path), len(sample.organs)))
            for i, s in enumerate(path):
                png = out_dir / (sun_tag(s) + ".png")
                A[i] = validate.organ_areas(png, extent, len(sample.organs))
            ref_areas[ref_res] = A
            D = A.T @ weights
            timing = timings[-1]
            per_pose = timing.get("per_pose", [])
            case_row["reference"][str(ref_res)] = {
                "res": ref_res,
                "repeat": max(1, args.reference_repeat),
                "n_suns": len(path),
                "wall_s": round(float(np.median(walls)), 4),
                "wall_s_repeats": [round(x, 4) for x in walls],
                "render_total_s": round(float(np.median(render_totals)), 4),
                "render_total_s_repeats": [round(x, 4) for x in render_totals],
                "startup_load_s": round(float(np.median(startups)), 4),
                "startup_load_s_repeats": [round(x, 4) for x in startups],
                "marginal_per_sun_s": round(float(np.median(render_totals)) / max(len(path), 1), 4),
                "per_pose_s": per_pose,
                "daily_total_m2h": round(float(D.sum()), 4),
                "boll_dose_m2h": [round(float(x), 8) for x in D[sample.is_boll]],
                "organ_dose_m2h": [round(float(x), 8) for x in D],
            }
            print(f"{case_id} reference res={ref_res:4d}  median_wall={np.median(walls):7.2f}s "
                  f"render={np.median(render_totals):7.2f}s  startup/load="
                  f"{np.median(startups):6.2f}s  walls={[round(x,2) for x in walls]}  "
                  f"boll={D[sample.is_boll].sum() / max(sample.area[sample.is_boll].sum(), 1e-12):.4f} h",
                  flush=True)

        # Metrics against the primary reference (lowest configured reference).
        primary_ref = min(refs) if refs and not args.no_reference else None
        metrics_rows = []
        if primary_ref is not None and primary_ref in ref_areas:
            ref_A = ref_areas[primary_ref]
            ref_D = ref_A.T @ weights
            px_area = (extent / primary_ref) ** 2
            min_dose = 4.0 * px_area * float(weights.sum())
            peak_px = ref_A.max(axis=0) / px_area
            boll = sample.is_boll
            positive_bolls = boll & (ref_D > 0)
            decile_threshold = float(np.percentile(ref_D[positive_bolls], 10))
            lowvis_decile = positive_bolls & (ref_D <= decile_threshold)
            tiny_peak = boll & (peak_px < 4.0) & (ref_D > 0)
            for res in resolutions:
                ours_D = raster_areas[res].T @ weights
                m = validate.metrics(ours_D, ref_D, min_area=min_dose)
                abs_boll = np.abs(ref_D[boll] - ours_D[boll])
                boll_zero = (ours_D[boll] <= 0) & (ref_D[boll] > 0)
                low_zero = (ours_D <= 0) & lowvis_decile
                low_half = (ours_D < 0.5 * ref_D) & lowvis_decile
                tiny_zero = (ours_D <= 0) & tiny_peak
                row = {
                    "case": case_id,
                    "raster_res": res,
                    "reference_res": primary_ref,
                    "min_daily_dose_m2h": round(float(min_dose), 10),
                    **m,
                    "boll_abs_p50_m2h": round(float(np.percentile(abs_boll, 50)), 8),
                    "boll_abs_p95_m2h": round(float(np.percentile(abs_boll, 95)), 8),
                    "boll_zero_miss_rate": round(
                        float(boll_zero.sum() / max((ref_D[boll] > 0).sum(), 1)), 4),
                    "boll_lowvis_decile_threshold_m2h": round(decile_threshold, 8),
                    "boll_lowvis_decile_n": int(lowvis_decile.sum()),
                    "boll_lowvis_decile_zero_miss_count": int(low_zero.sum()),
                    "boll_lowvis_decile_zero_miss_rate": round(
                        float(low_zero.sum() / max(lowvis_decile.sum(), 1)), 4),
                    "boll_lowvis_decile_half_miss_rate": round(
                        float(low_half.sum() / max(lowvis_decile.sum(), 1)), 4),
                    "boll_tiny_peak_n": int(tiny_peak.sum()),
                    "boll_tiny_peak_zero_miss_rate": round(
                        float(tiny_zero.sum() / max(tiny_peak.sum(), 1)), 4),
                    "boll_tiny_peak_px_threshold": 4.0,
                }
                metrics_rows.append(row)
                print(f"{case_id} vs ref {primary_ref} res={res:4d}  wape={m['wape']:.4f}  "
                      f"ratio={m['total_ratio']:.4f}  median={m['median_rel']:.4f}  "
                      f"lowvis_decile_miss={row['boll_lowvis_decile_zero_miss_rate']:.3f}", flush=True)
        case_row["metrics"] = metrics_rows
        payload["cases"].append(case_row)
        for m in metrics_rows:
            res_key = str(m["raster_res"])
            payload["rows"].append({
                "case": f"{case_id}_r{res_key}",
                "raster_res": m["raster_res"],
                "reference_res": m["reference_res"],
                "wape": m["wape"],
                "total_ratio": m["total_ratio"],
                "median_rel": m["median_rel"],
                "p95_rel": m["p95_rel"],
                "boll_abs_p95_m2h": m["boll_abs_p95_m2h"],
                "boll_lowvis_decile_n": m["boll_lowvis_decile_n"],
                "boll_lowvis_decile_zero_miss_count": m["boll_lowvis_decile_zero_miss_count"],
                "boll_lowvis_decile_zero_miss_rate": m["boll_lowvis_decile_zero_miss_rate"],
                "boll_lowvis_decile_half_miss_rate": m["boll_lowvis_decile_half_miss_rate"],
                "raster_total_s": case_row["raster"][res_key]["total_s"],
                "raster_repeat": case_row["raster"][res_key]["repeat"],
            })
        for ref_key, ref_row in case_row["reference"].items():
            payload["rows"].append({
                "case": f"{case_id}_ref{ref_key}",
                "reference_res": int(ref_key),
                "cycles_wall_s": ref_row["wall_s"],
                "cycles_render_s": ref_row["render_total_s"],
                "cycles_startup_s": ref_row["startup_load_s"],
                "cycles_marginal_s": ref_row["marginal_per_sun_s"],
                "cycles_repeat": ref_row["repeat"],
            })

    # Whole-day timing and convergence summaries.
    payload["summary"] = {
        "n_cases": len(payload["cases"]),
        "n_suns": len(path),
        "reference_res": refs,
        "resolutions": resolutions,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    try:
        label = out.relative_to(ROOT)
    except ValueError:
        label = out
    print(f"-> {label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
