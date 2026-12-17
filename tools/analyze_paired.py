"""R2/main-4 paired defoliation analysis from the daily benchmark.

The intact and 60%-defoliated canopies contain the same 210 bolls with identical
geometry and surface area; defoliation removes leaf organs only.  This script
uses the per-boll daily doses in ``results/daily/daily.json`` to report:

* the paired absolute gain distribution (primary) and relative gain (auxiliary);
* per-boll errors against the 1024-px reference and the 1024/2048 convergence;
* a per-boll tolerance and the resolved-positive-gain fraction;
* the monotonicity check on the paired differences.

    python tools/analyze_paired.py

Writes ``results/paired/paired.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments

ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "results" / "daily" / "daily.json"
OUT = ROOT / "results" / "paired" / "paired.json"
E3CFG = ROOT / "configs" / "e3_management.yaml"
DAILYCFG = ROOT / "configs" / "daily_benchmark.yaml"


def boll_area(case_id: str, cfg: dict, daily_cfg: dict) -> np.ndarray:
    case = next(c for c in daily_cfg["cases"] if c["id"] == case_id)
    sample = budget.build_sample(case["params"], daily_cfg["tt"])
    return sample.area[sample.is_boll]


def dose_vector(case: dict, res: int, source: str) -> np.ndarray:
    return np.asarray(case[source][str(res)]["boll_dose_m2h"], float)


def boll_errors(ours: np.ndarray, ref: np.ndarray) -> dict:
    """Boll-class WAPE and relative-error quantiles against a reference."""
    mask = ref > 0
    if not mask.any():
        return {"wape": None, "median_rel": None, "p95_rel": None}
    rel = np.abs(ref[mask] - ours[mask]) / np.maximum(
        np.maximum(ref[mask], ours[mask]), 1e-12)
    return {
        "wape": round(float(np.abs(ref - ours).sum() / ref.sum()), 6),
        "median_rel": round(float(np.median(rel)), 6),
        "p95_rel": round(float(np.percentile(rel, 95)), 6),
    }


def boot_ci(x: np.ndarray, fn, rng: np.random.Generator, n: int = 2000) -> list[float]:
    vals = []
    for _ in range(n):
        vals.append(fn(x[rng.integers(0, len(x), len(x))]))
    return [round(float(v), 8) for v in np.percentile(vals, [2.5, 97.5])]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily", default=str(DAILY))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--experiment", default="paired")
    args = ap.parse_args()

    daily = json.loads(Path(args.daily).read_text(encoding="utf-8"))
    e3cfg = config.load_experiment(E3CFG)
    dcfg = config.load_experiment(DAILYCFG)
    working_res = int(e3cfg["beam"]["res"])
    ref_res = min(int(x) for x in daily["reference_res"])
    ref2_res = max(int(x) for x in daily["reference_res"])

    # Absolute resolution: four reference pixels times the summed clearsky
    # weight, as already recorded by the daily benchmark for the reference
    # organ quantiles.  It is the same rule on both reference resolutions.
    abs_tol_values = sorted({
        float(m["min_daily_dose_m2h"])
        for case in daily["cases"] for m in case.get("metrics", [])
        if "min_daily_dose_m2h" in m
    })
    if not abs_tol_values:
        raise SystemExit("daily result has no min_daily_dose_m2h")
    abs_tol = abs_tol_values[0]
    if any(abs(x - abs_tol) > 1e-12 for x in abs_tol_values):
        raise SystemExit("min_daily_dose_m2h differs across rows")

    cases = {c["id"]: c for c in daily["cases"]}
    intact = cases["d0_t15"]
    defol = cases["d60_t15"]

    a_intact = boll_area("d0_t15", e3cfg, dcfg)
    a_defol = boll_area("d60_t15", e3cfg, dcfg)
    if len(a_intact) != len(a_defol) or not np.allclose(a_intact, a_defol):
        raise SystemExit("boll sets differ between intact and defoliated canopies")

    d0 = dose_vector(intact, working_res, "raster")
    d60 = dose_vector(defol, working_res, "raster")
    f0 = dose_vector(intact, ref_res, "reference")
    f60 = dose_vector(defol, ref_res, "reference")
    g0 = dose_vector(intact, ref2_res, "reference")
    g60 = dose_vector(defol, ref2_res, "reference")
    if len({len(d0), len(d60), len(f0), len(f60), len(g0), len(g60)}) != 1:
        raise SystemExit("daily boll vectors differ in length")

    delta = d60 - d0
    delta_ref = f60 - f0
    delta_ref2 = g60 - g0
    delta_per_area = delta / a_intact
    positive = d0 > 0

    # Per-boll numerical tolerance: twice-checked against the two references.
    # Kept as a diagnostic; the primary "resolved" rule below uses one
    # pre-specified absolute tolerance applied to both references.
    tol = np.maximum(np.abs(delta - delta_ref), np.abs(delta_ref - delta_ref2))
    tolerance_resolved = delta > tol
    resolved = (delta_ref > abs_tol) & (delta_ref2 > abs_tol)
    raster_positive = delta > 0
    sign_concordance_1024 = (raster_positive == (delta_ref > 0))
    sign_concordance_2048 = (raster_positive == (delta_ref2 > 0))
    sensitivity_1024 = float(
        (raster_positive & (delta_ref > 0)).sum() / max((delta_ref > 0).sum(), 1))
    sensitivity_2048 = float(
        (raster_positive & (delta_ref2 > 0)).sum() / max((delta_ref2 > 0).sum(), 1))

    # Relative gain (auxiliary) only for bolls with a positive intact dose.
    gain = np.full(len(d0), np.nan)
    gain[positive] = delta[positive] / d0[positive]
    gain_ref = np.full(len(d0), np.nan)
    gain_ref[positive] = delta_ref[positive] / f0[positive]

    # Class-level numbers.
    total0 = float(intact["raster"][str(working_res)]["daily_total_m2h"])
    total60 = float(defol["raster"][str(working_res)]["daily_total_m2h"])
    boll0_per_area = float(d0.sum() / a_intact.sum())
    boll60_per_area = float(d60.sum() / a_defol.sum())

    # Geometry labels for the per-boll arrays (same order as the dose vectors).
    geom_case = next(c for c in dcfg["cases"] if c["id"] == "d0_t15")
    geom_sample = budget.build_sample(geom_case["params"], dcfg["tt"])
    bolls = [o for o in geom_sample.organs if o.kind == "boll"]
    boll_plant = [int(o.plant) for o in bolls]
    boll_z = [round(float(o.verts[:, 2].mean()), 4) for o in bolls]

    # Concentration of the positive paired gain.  Ranking ties are broken by
    # ascending boll index (stable, so the top-k membership is reproducible).
    def top_k(v: np.ndarray, k: int) -> np.ndarray:
        v = np.asarray(v, float)
        return np.lexsort((np.arange(len(v)), -v))[:k]

    def top_share(v: np.ndarray, k: int) -> tuple[float | None, np.ndarray]:
        pos = np.maximum(np.asarray(v, float), 0.0)
        order = top_k(v, k)
        total = float(pos.sum())
        share = float(pos[order].sum() / total) if total > 0 else None
        return share, order

    pos_delta = delta[delta > 0]
    n_pos_delta = int(len(pos_delta))
    n_zero_delta = int((delta == 0).sum())
    sorted_pos = np.sort(pos_delta)
    k10 = max(1, int(round(0.10 * len(delta))))
    k20 = max(1, int(round(0.20 * len(delta))))
    top10_share, top_indices = top_share(delta, k10)
    top20_share, _ = top_share(delta, k20)
    top1024_share, top1024_indices = top_share(delta_ref, k10)
    top2048_share, top2048_indices = top_share(delta_ref2, k10)
    overlap_288_1024 = len(set(top_indices) & set(top1024_indices))
    overlap_288_2048 = len(set(top_indices) & set(top2048_indices))
    overlap_1024_2048 = len(set(top1024_indices) & set(top2048_indices))
    tie_at_cutoff = {
        "288": bool(len(delta) > k10 and
                    np.sort(delta)[-k10] == np.sort(delta)[-(k10 + 1)]),
        "1024": bool(len(delta_ref) > k10 and
                     np.sort(delta_ref)[-k10] == np.sort(delta_ref)[-(k10 + 1)]),
        "2048": bool(len(delta_ref2) > k10 and
                     np.sort(delta_ref2)[-k10] == np.sort(delta_ref2)[-(k10 + 1)]),
    }
    gini = None
    if n_pos_delta:
        ranks = np.arange(1, n_pos_delta + 1)
        gini = float(2 * np.sum(ranks * sorted_pos) / (n_pos_delta * sorted_pos.sum())
                     - (n_pos_delta + 1) / n_pos_delta)

    # Per-boll errors and reference convergence.
    err_work_intact = boll_errors(d0, f0)
    err_work_defol = boll_errors(d60, f60)
    err_ref_intact = boll_errors(f0, g0)
    err_ref_defol = boll_errors(f60, g60)
    paired_err = np.abs(delta - delta_ref)
    paired_conv = np.abs(delta_ref - delta_ref2)

    rng = np.random.default_rng(20261217)
    boot = {
        "seed": 20261217,
        "n_resamples": 2000,
        "abs_per_area_median_ci95": boot_ci(delta_per_area, np.median, rng),
        "absolute_median_m2h_ci95": boot_ci(delta, np.median, rng),
        "resolved_positive_fraction_all_ci95": boot_ci(
            resolved.astype(float), np.mean, rng),
    }

    payload = experiments.envelope(args.experiment, e3cfg)
    payload.update({
        "experiment": args.experiment,
        "source": str(Path(args.daily)),
        "date": daily["date"],
        "step_min": daily["step_min"],
        "working_raster_res": working_res,
        "reference_res": ref_res,
        "reference2_res": ref2_res,
        "n_bolls": int(len(d0)),
        "boll_area_m2": round(float(a_intact.sum()), 8),
        "boll_area_identical": bool(np.allclose(a_intact, a_defol)),
        "n_bolls_with_positive_intact_dose": int(positive.sum()),
        "n_zero_baseline_bolls": int((~positive).sum()),
        "n_zero_intact_positive_defol": int(((d0 <= 0) & (d60 > 0)).sum()),
        "zero_baseline_rule": "relative gain is undefined for zero intact dose; "
                              "excluded from the relative-gain denominator",
        "canopy_total_m2h": {
            "intact": round(total0, 4), "defoliated": round(total60, 4),
            "change_abs": round(total60 - total0, 4),
            "change_rel": round((total60 - total0) / total0, 4),
        },
        "boll_dose_per_area_h": {
            "intact": round(boll0_per_area, 6),
            "defoliated": round(boll60_per_area, 6),
            "change_rel": round((boll60_per_area - boll0_per_area) / boll0_per_area, 6),
        },
        "absolute_gain": {
            "n_all": int(len(delta)),
            "n_positive_baseline": int(positive.sum()),
            "median_m2h": round(float(np.median(delta)), 8),
            "p25_m2h": round(float(np.percentile(delta, 25)), 8),
            "p75_m2h": round(float(np.percentile(delta, 75)), 8),
            "median_per_area_h": round(float(np.median(delta_per_area)), 8),
            "p25_per_area_h": round(float(np.percentile(delta_per_area, 25)), 8),
            "p75_per_area_h": round(float(np.percentile(delta_per_area, 75)), 8),
            "positive_n": int((delta > 0).sum()),
            "positive_fraction": round(float((delta > 0).mean()), 6),
        },
        "relative_gain": {
            "n_valid": int(np.isfinite(gain).sum()),
            "median": round(float(np.nanmedian(gain)), 6),
            "p25": round(float(np.nanpercentile(gain, 25)), 6),
            "p75": round(float(np.nanpercentile(gain, 75)), 6),
            "mean": round(float(np.nanmean(gain)), 6),
            "fraction_positive": round(float((gain[positive] > 0).mean()), 6),
            "reference_median": round(float(np.nanmedian(gain_ref)), 6),
            "reference_fraction_positive": round(float((gain_ref[positive] > 0).mean()), 6),
        },
        "resolution_criterion": {
            "absolute_tolerance_m2h": round(float(abs_tol), 10),
            "definition": "four 1024-px reference pixels times the summed clearsky day "
                          "weight (the daily benchmark min_daily_dose_m2h)",
            "rule": "resolved positive iff delta_1024 > tol and delta_2048 > tol",
            "tie_rule": "descending DeltaD; ties broken by ascending boll index",
        },
        "per_boll_error": {
            "working_wape_intact": err_work_intact["wape"],
            "working_wape_defoliated": err_work_defol["wape"],
            "working_p95_rel_intact": err_work_intact["p95_rel"],
            "working_p95_rel_defoliated": err_work_defol["p95_rel"],
            "reference_convergence_wape_intact": err_ref_intact["wape"],
            "reference_convergence_wape_defoliated": err_ref_defol["wape"],
            "reference_convergence_p95_intact": err_ref_intact["p95_rel"],
            "reference_convergence_p95_defoliated": err_ref_defol["p95_rel"],
            "paired_diff_error_median_m2h": round(float(np.median(paired_err)), 8),
            "paired_diff_error_p95_m2h": round(float(np.percentile(paired_err, 95)), 8),
            "reference_paired_diff_convergence_median_m2h": round(
                float(np.median(paired_conv)), 8),
            "reference_paired_diff_convergence_p95_m2h": round(
                float(np.percentile(paired_conv, 95)), 8),
            "tolerance_definition": "max(|delta_288-delta_1024|, |delta_1024-delta_2048|) "
                                    "per boll, in m2*h",
            "tolerance_median_m2h": round(float(np.median(tol)), 8),
            "tolerance_p95_m2h": round(float(np.percentile(tol, 95)), 8),
            "absolute_tolerance_m2h": round(float(abs_tol), 10),
            "resolved_positive_n_all": int(resolved.sum()),
            "resolved_positive_fraction_all": round(float(resolved.mean()), 6),
            "resolved_positive_n_positive_baseline": int((resolved & positive).sum()),
            "resolved_positive_fraction_positive_baseline": round(
                float((resolved & positive).sum() / max(positive.sum(), 1)), 6),
            "per_boll_tolerance_resolved_n_all": int(tolerance_resolved.sum()),
            "per_boll_tolerance_resolved_fraction_all": round(
                float(tolerance_resolved.mean()), 6),
            "raster_positive_n": int(raster_positive.sum()),
            "raster_positive_fraction": round(float(raster_positive.mean()), 6),
            "raster_positive_all_reference_positive_n": int(
                (raster_positive & (delta_ref > 0) & (delta_ref2 > 0)).sum()),
            "raster_positive_not_resolved_n": int((raster_positive & ~resolved).sum()),
            "reference_positive_1024_n": int((delta_ref > 0).sum()),
            "reference_positive_2048_n": int((delta_ref2 > 0).sum()),
            "both_reference_positive_n": int(
                ((delta_ref > 0) & (delta_ref2 > 0)).sum()),
            "sign_concordance_1024_n": int(sign_concordance_1024.sum()),
            "sign_concordance_1024_fraction": round(
                float(sign_concordance_1024.mean()), 6),
            "sign_concordance_2048_n": int(sign_concordance_2048.sum()),
            "sign_concordance_2048_fraction": round(
                float(sign_concordance_2048.mean()), 6),
            "sensitivity_1024": round(sensitivity_1024, 6),
            "sensitivity_2048": round(sensitivity_2048, 6),
        },
        "monotonicity": {
            "raster_negative_n": int((delta < 0).sum()),
            "raster_min_m2h": round(float(delta.min()), 8),
            "reference_1024_negative_n": int((delta_ref < 0).sum()),
            "reference_1024_min_m2h": round(float(delta_ref.min()), 8),
            "reference_2048_negative_n": int((delta_ref2 < 0).sum()),
            "reference_2048_min_m2h": round(float(delta_ref2.min()), 8),
            "note": "tiny negative values are evaluated against the per-boll tolerance",
        },
        "bootstrap": boot,
        "concentration": {
            "n_bolls": int(len(delta)),
            "positive_gain_n": n_pos_delta,
            "zero_gain_n": n_zero_delta,
            "positive_gain_n_1024": int((delta_ref > 0).sum()),
            "positive_gain_n_2048": int((delta_ref2 > 0).sum()),
            "top_decile_n": k10,
            "top_decile_share": round(top10_share, 6) if top10_share is not None else None,
            "top_decile_share_1024": round(top1024_share, 6) if top1024_share is not None else None,
            "top_decile_share_2048": round(top2048_share, 6) if top2048_share is not None else None,
            "top_decile_overlap_288_1024": int(overlap_288_1024),
            "top_decile_overlap_288_2048": int(overlap_288_2048),
            "top_decile_overlap_1024_2048": int(overlap_1024_2048),
            "top_decile_tie_at_cutoff_288": tie_at_cutoff["288"],
            "top_decile_tie_at_cutoff_1024": tie_at_cutoff["1024"],
            "top_decile_tie_at_cutoff_2048": tie_at_cutoff["2048"],
            "top_quintile_n": k20,
            "top_quintile_share": round(top20_share, 6) if top20_share is not None else None,
            "gini_positive_gain": round(gini, 6) if gini is not None else None,
            "top_decile_boll_indices": [int(i) for i in top_indices],
            "top_decile_boll_indices_1024": [int(i) for i in top1024_indices],
            "top_decile_boll_indices_2048": [int(i) for i in top2048_indices],
            "ranking_quantity": "DeltaD = D_defol - D_intact (m2*h), descending; "
                                "ties by ascending boll index",
        },
        "boll_plant": boll_plant,
        "boll_z_m": boll_z,
        "boll_delta_m2h": [round(float(x), 8) for x in delta],
        "boll_delta_reference_1024_m2h": [round(float(x), 8) for x in delta_ref],
        "boll_delta_reference_2048_m2h": [round(float(x), 8) for x in delta_ref2],
        "boll_delta_per_area_h": [round(float(x), 8) for x in delta_per_area],
        "boll_tolerance_m2h": [round(float(x), 8) for x in tol],
        "boll_tolerance_resolved_positive": [bool(x) for x in tolerance_resolved],
        "boll_raster_positive": [bool(x) for x in raster_positive],
        "boll_resolved_positive": [bool(x) for x in resolved],
        "boll_gains_working": [round(float(x), 8) if np.isfinite(x) else None
                               for x in gain],
        "rows": [{
            "case": "d0_vs_d60",
            "n_bolls": int(len(d0)),
            "n_positive_baseline": int(positive.sum()),
            "n_zero_baseline": int((~positive).sum()),
            "boll_area_m2": round(float(a_intact.sum()), 8),
            "absolute_median_m2h": round(float(np.median(delta)), 8),
            "absolute_p25_m2h": round(float(np.percentile(delta, 25)), 8),
            "absolute_p75_m2h": round(float(np.percentile(delta, 75)), 8),
            "absolute_median_per_area_h": round(float(np.median(delta_per_area)), 8),
            "absolute_p25_per_area_h": round(float(np.percentile(delta_per_area, 25)), 8),
            "absolute_p75_per_area_h": round(float(np.percentile(delta_per_area, 75)), 8),
            "relative_median": round(float(np.nanmedian(gain)), 6),
            "relative_p25": round(float(np.nanpercentile(gain, 25)), 6),
            "relative_p75": round(float(np.nanpercentile(gain, 75)), 6),
            "relative_fraction_positive": round(float((gain[positive] > 0).mean()), 6),
            "working_wape_intact": err_work_intact["wape"],
            "working_wape_defoliated": err_work_defol["wape"],
            "working_p95_intact": err_work_intact["p95_rel"],
            "working_p95_defoliated": err_work_defol["p95_rel"],
            "reference_convergence_wape_intact": err_ref_intact["wape"],
            "reference_convergence_wape_defoliated": err_ref_defol["wape"],
            "reference_convergence_p95_intact": err_ref_intact["p95_rel"],
            "reference_convergence_p95_defoliated": err_ref_defol["p95_rel"],
            "paired_diff_error_median_m2h": round(float(np.median(paired_err)), 8),
            "paired_diff_error_p95_m2h": round(float(np.percentile(paired_err, 95)), 8),
            "reference_paired_diff_convergence_p95_m2h": round(
                float(np.percentile(paired_conv, 95)), 8),
            "tolerance_median_m2h": round(float(np.median(tol)), 8),
            "absolute_tolerance_m2h": round(float(abs_tol), 10),
            "resolved_positive_n_all": int(resolved.sum()),
            "resolved_positive_fraction_all": round(float(resolved.mean()), 6),
            "resolved_positive_n_positive_baseline": int((resolved & positive).sum()),
            "resolved_positive_fraction_positive_baseline": round(
                float((resolved & positive).sum() / max(positive.sum(), 1)), 6),
            "per_boll_tolerance_resolved_n_all": int(tolerance_resolved.sum()),
            "per_boll_tolerance_resolved_fraction_all": round(
                float(tolerance_resolved.mean()), 6),
            "raster_positive_n": int(raster_positive.sum()),
            "raster_positive_fraction": round(float(raster_positive.mean()), 6),
            "raster_positive_all_reference_positive_n": int(
                (raster_positive & (delta_ref > 0) & (delta_ref2 > 0)).sum()),
            "raster_positive_not_resolved_n": int((raster_positive & ~resolved).sum()),
            "reference_positive_1024_n": int((delta_ref > 0).sum()),
            "reference_positive_2048_n": int((delta_ref2 > 0).sum()),
            "both_reference_positive_n": int(
                ((delta_ref > 0) & (delta_ref2 > 0)).sum()),
            "sign_concordance_1024_n": int(sign_concordance_1024.sum()),
            "sign_concordance_1024_fraction": round(
                float(sign_concordance_1024.mean()), 6),
            "sign_concordance_2048_n": int(sign_concordance_2048.sum()),
            "sign_concordance_2048_fraction": round(
                float(sign_concordance_2048.mean()), 6),
            "sensitivity_1024": round(sensitivity_1024, 6),
            "sensitivity_2048": round(sensitivity_2048, 6),
            "positive_gain_n": n_pos_delta,
            "zero_gain_n": n_zero_delta,
            "top_decile_n": k10,
            "top_quintile_n": k20,
            "top_decile_share": round(top10_share, 6) if top10_share is not None else None,
            "top_decile_share_1024": round(top1024_share, 6) if top1024_share is not None else None,
            "top_decile_share_2048": round(top2048_share, 6) if top2048_share is not None else None,
            "top_decile_overlap_288_1024": int(overlap_288_1024),
            "top_decile_overlap_288_2048": int(overlap_288_2048),
            "top_decile_overlap_1024_2048": int(overlap_1024_2048),
            "top_quintile_share": round(top20_share, 6) if top20_share is not None else None,
            "gini_positive_gain": round(gini, 6) if gini is not None else None,
            "raster_negative_n": int((delta < 0).sum()),
            "reference_1024_negative_n": int((delta_ref < 0).sum()),
            "reference_2048_negative_n": int((delta_ref2 < 0).sum()),
            "canopy_total_intact": round(total0, 4),
            "canopy_total_defoliated": round(total60, 4),
            "boll_dose_intact": round(boll0_per_area, 6),
            "boll_dose_defoliated": round(boll60_per_area, 6),
        }],
    })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    try:
        label = out.relative_to(ROOT)
    except ValueError:
        label = out
    print(f"-> {label}")
    print(f"bolls={len(d0)} positive_baseline={int(positive.sum())} "
          f"zero_baseline={int((~positive).sum())}")
    print(f"total {total0:.3f} -> {total60:.3f} m2h ({(total60-total0)/total0:+.1%})")
    print(f"boll/area {boll0_per_area:.4f} -> {boll60_per_area:.4f} h "
          f"({(boll60_per_area-boll0_per_area)/boll0_per_area:+.1%})")
    print(f"abs median {np.median(delta_per_area):.5f} h "
          f"[P25 {np.percentile(delta_per_area,25):.5f}, P75 {np.percentile(delta_per_area,75):.5f}]")
    print(f"resolved positive {resolved.sum()}/{len(resolved)} "
          f"({resolved.mean():.1%}); relative median {np.nanmedian(gain):+.3%}; "
          f"negative raster/ref/ref2 = {(delta<0).sum()}/{(delta_ref<0).sum()}/{(delta_ref2<0).sum()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
