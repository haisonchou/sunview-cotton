"""Explain one top-21 boll that the noon snapshot misses (review-5 W5 #93).

Selection rule (pre-specified): on 30 July 2024, among the bolls in the full-day
1024-px reference top 21 that are absent from the noon 1024-px top 21, take the
one with the largest full-day reference gain.  The example is checked against
the 288-px full-day/noon top-21 membership and then profiled direction by
direction: DeltaA(t) = A_defol(t) - A_intact(t) and the irradiance-weighted
DeltaD(t).

    python tools/analyze_example_boll.py

Writes `results/snapshot/example_boll.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, solar, validate

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "daily_benchmark.yaml"
DAILY = ROOT / "results" / "daily" / "daily.json"
PAIRED = ROOT / "results" / "paired" / "paired.json"
OUT = ROOT / "results" / "snapshot" / "example_boll.json"
DATE = "2024-07-30"
TOP_K = 21


def tag(s: solar.Sun) -> str:
    return f"id_s{s.elev:04.1f}_a{s.az:05.1f}"


def top_k(values: np.ndarray, k: int = TOP_K) -> np.ndarray:
    values = np.asarray(values, float)
    return np.lexsort((np.arange(len(values)), -values))[:k]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    cfg = config.load_experiment(CFG)
    site = cfg["site"]
    extent = float(cfg["beam"]["extent_m"])
    daily = json.loads(DAILY.read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in daily["cases"]}

    samples = {}
    for case_id in ("d0_t15", "d60_t15"):
        item = next(c for c in cfg["cases"] if c["id"] == case_id)
        samples[case_id] = budget.build_sample(item["params"], cfg["tt"])
    boll = {cid: samples[cid].is_boll for cid in samples}

    path = solar.sun_path(DATE, site, step_min=15)
    weights = np.array([budget.beam_weight(s.elev, "clearsky") * s.weight_h
                        for s in path])
    noon_hour, _ = solar.solar_noon(DATE, site)
    noon_i = int(np.argmin([abs(s.hour - noon_hour) for s in path]))

    # Decode the 1024-px reference directions for the two canopies.
    A = {}
    for case_id in ("d0_t15", "d60_t15"):
        base = ROOT / "out" / "daily" / DATE / "id" / case_id / "r1024"
        A[case_id] = np.array([
            validate.organ_areas(base / (tag(s) + ".png"), extent,
                                 len(samples[case_id].organs))
            for s in path])
    per_case = {
        case_id: A[case_id][:, boll[case_id]] for case_id in ("d0_t15", "d60_t15")
    }
    full = (per_case["d60_t15"].T @ weights) - (per_case["d0_t15"].T @ weights)
    noon = ((per_case["d60_t15"][noon_i] - per_case["d0_t15"][noon_i])
            * weights[noon_i])

    # 288-px memberships, read from the daily raster and one noon calculation.
    d0_288 = np.asarray(cases["d0_t15"]["raster"]["288"]["boll_dose_m2h"])
    d60_288 = np.asarray(cases["d60_t15"]["raster"]["288"]["boll_dose_m2h"])
    full_288 = d60_288 - d0_288
    A0 = budget.beam_area(samples["d0_t15"], path[noon_i].elev, path[noon_i].az,
                          res=288, extent_m=extent)
    A60 = budget.beam_area(samples["d60_t15"], path[noon_i].elev, path[noon_i].az,
                           res=288, extent_m=extent)
    noon_288 = (A60[boll["d60_t15"]] - A0[boll["d0_t15"]]) * weights[noon_i]

    full_top = set(top_k(full).tolist())
    noon_top = set(top_k(noon).tolist())
    missed = sorted(full_top - noon_top, key=lambda i: -full[i])
    if not missed:
        raise SystemExit("no missed bolls: the selection task has no examples")
    example = int(missed[0])
    full_288_top = set(top_k(full_288).tolist())
    noon_288_top = set(top_k(noon_288).tolist())

    # Per-direction profile of the example (1024-px reference).
    dA = per_case["d60_t15"][:, example] - per_case["d0_t15"][:, example]
    dD = dA * weights
    rank = np.argsort(dD)[::-1]
    third = len(path) // 3
    third_sums = [float(dD[:third].sum()), float(dD[third:2 * third].sum()),
                  float(dD[2 * third:].sum())]

    # Summary across every missed boll; guards against hand-picking.
    missed_rows = []
    for idx in missed:
        v = ((per_case["d60_t15"][:, idx] - per_case["d0_t15"][:, idx]) * weights)
        order = np.argsort(v)[::-1]
        missed_rows.append({
            "boll_index": int(idx),
            "full_gain_1024_m2h": round(float(full[idx]), 8),
            "noon_gain_1024_m2h": round(float(noon[idx]), 8),
            "peak_hour_1024": path[int(order[0])].hour,
            "peak_elev_1024": round(float(path[int(order[0])].elev), 1),
            "morning_third_share_1024": round(
                float(v[:third].sum() / max(v.sum(), 1e-12)), 4),
            "full_288_top21": bool(idx in full_288_top),
            "noon_288_top21": bool(idx in noon_288_top),
        })

    plants = [o for o in samples["d0_t15"].organs if o.kind == "boll"]
    z = round(float(plants[example].verts[:, 2].mean()), 4)
    plant = int(plants[example].plant)

    boll = {
        "boll_index": example,
        "plant": plant,
        "z_m": z,
        "full_gain_1024_m2h": round(float(full[example]), 8),
        "noon_gain_1024_m2h": round(float(noon[example]), 8),
        "noon_share_of_full": round(
            float(noon[example] / max(full[example], 1e-12)), 6),
        "full_gain_288_m2h": round(float(full_288[example]), 8),
        "noon_gain_288_m2h": round(float(noon_288[example]), 8),
        "in_full_1024_top21": True,
        "in_noon_1024_top21": False,
        "in_full_288_top21": bool(example in full_288_top),
        "in_noon_288_top21": bool(example in noon_288_top),
        "peak_hour_1024": path[int(rank[0])].hour,
        "peak_elev_1024": round(float(path[int(rank[0])].elev), 1),
        "morning_third_share_1024": round(
            float(third_sums[0] / max(float(dD.sum()), 1e-12)), 4),
        "third_sums_1024": [round(x, 8) for x in third_sums],
        "hours": [s.hour for s in path],
        "deltaA_1024_m2": [round(float(x), 8) for x in dA],
        "deltaD_1024_m2h": [round(float(x), 8) for x in dD],
        "peak_area_hour_1024": path[int(np.argmax(dA))].hour,
    }

    payload = experiments.envelope("example_boll", cfg)
    payload.update({
        "experiment": "example_boll",
        "date": DATE,
        "top_k": TOP_K,
        "noon_hour": noon_hour,
        "selection_rule": "among full-day 1024-px reference top-21 bolls absent "
                          "from the noon 1024-px top 21, take the largest full-day "
                          "reference gain; verify full/noon 288-px membership",
        "boll": boll,
        "missed_bolls": missed_rows,
        "missed_summary": {
            "n_missed": len(missed_rows),
            "n_peak_9_to_11": sum(9.0 <= r["peak_hour_1024"] <= 11.5
                                  for r in missed_rows),
            "peak_hours": [r["peak_hour_1024"] for r in missed_rows],
        },
        "summary": {
            "boll_index": example,
            "morning_third_share_1024": boll["morning_third_share_1024"],
            "noon_share_of_full": boll["noon_share_of_full"],
            "n_missed": len(missed_rows),
            "n_peak_9_to_11": sum(9.0 <= r["peak_hour_1024"] <= 11.5
                                  for r in missed_rows),
        },
    })
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"boll {example} plant {plant} z {z} m; full {full[example]:.6f}, "
          f"noon {noon[example]:.6f}; peak {path[int(rank[0])].hour:.2f} h; "
          f"morning third {100*third_sums[0]/dD.sum():.1f}%")
    print(f"missed bolls {len(missed_rows)}, peaks 9-11 h: "
          f"{payload['missed_summary']['n_peak_9_to_11']}")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
