"""Direction-sampling budget for the top-21 boll selection task (review-5 W5).

For each date, a fixed set of N directions is sampled from the 15-minute sun
path: N=1 uses the direction closest to solar noon; N=3 is the fixed
early/noon/late triple; every other N uses N evenly spaced indices including
the first and last sampled direction.  Candidate gains are accumulated from the
288-px raster at those N directions and ranked by the top 21; the selection is
scored against the full-day 1024- and 2048-px references.

    python tools/analyze_sampling_budget.py

Writes `results/snapshot/sampling_budget.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, solar

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs" / "daily_benchmark.yaml"
DATES = [
    ("2024-07-30", ROOT / "results" / "daily" / "daily.json"),
    ("2024-09-30", ROOT / "results" / "robustness" / "daily_2024-09-30.json"),
]
OUT = ROOT / "results" / "snapshot" / "sampling_budget.json"
TOP_K = 21
N_SET = (1, 2, 3, 5, 7, 9, 11, 15, 21, 31)
REFS = (1024, 2048)


def top_k(values: np.ndarray, k: int = TOP_K) -> np.ndarray:
    values = np.asarray(values, float)
    return np.lexsort((np.arange(len(values)), -values))[:k]


def select_indices(n_suns: int, n_dirs: int, noon_i: int) -> np.ndarray:
    if n_dirs == 1:
        return np.array([noon_i], dtype=int)
    if n_dirs == 3:
        return np.array([0, noon_i, n_suns - 1], dtype=int)
    return np.unique(np.round(np.linspace(0, n_suns - 1, n_dirs)).astype(int))


def evaluate(selected: np.ndarray, reference: np.ndarray) -> dict:
    ref_top = top_k(reference)
    hits = len(set(selected.tolist()) & set(ref_top.tolist()))
    positive = np.maximum(reference, 0.0)
    return {
        "hits": int(hits),
        "coverage": round(float(positive[selected].sum()
                                / max(positive.sum(), 1e-12)), 6),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    cfg = config.load_experiment(CFG)
    site = cfg["site"]
    extent = float(cfg["beam"]["extent_m"])

    samples = {}
    for case_id in ("d0_t15", "d60_t15"):
        item = next(c for c in cfg["cases"] if c["id"] == case_id)
        samples[case_id] = budget.build_sample(item["params"], cfg["tt"])
    boll = {cid: samples[cid].is_boll for cid in samples}

    payload = experiments.envelope("sampling_budget", cfg)
    payload.update({
        "experiment": "sampling_budget",
        "top_k": TOP_K,
        "ranking_quantity": "DeltaD = D_defol - D_intact (m2*h), descending; "
                            "ties by ascending boll index",
        "coverage_definition": "sum of positive reference gains of selected bolls / "
                               "sum of positive reference gains over all bolls",
        "direction_rule": "N=1: nearest solar noon; N=3: first/noon/last sampled "
                          "direction; other N: N evenly spaced path indices including "
                          "first and last; 15-min sun path above 3 degrees",
        "n_set": list(N_SET) + ["full"],
        "dates": {},
        "rows": [],
    })

    for date, daily_path in DATES:
        daily = json.loads(Path(daily_path).read_text(encoding="utf-8"))
        cases = {c["id"]: c for c in daily["cases"]}
        path = solar.sun_path(date, site, step_min=15)
        weights = np.array([budget.beam_weight(s.elev, "clearsky") * s.weight_h
                            for s in path])
        noon_hour, _ = solar.solar_noon(date, site)
        noon_i = int(np.argmin([abs(s.hour - noon_hour) for s in path]))

        # 288-px directional areas are not stored; recompute the path once.
        per_case = {}
        for case_id in ("d0_t15", "d60_t15"):
            sample = samples[case_id]
            per_case[case_id] = np.array([
                budget.beam_area(sample, s.elev, s.az, res=288, extent_m=extent)
                for s in path])
        per_dir = (per_case["d60_t15"][:, boll["d60_t15"]]
                   - per_case["d0_t15"][:, boll["d0_t15"]]) * weights[:, None]

        reference = {
            res: (np.asarray(cases["d60_t15"]["reference"][str(res)]["boll_dose_m2h"])
                  - np.asarray(cases["d0_t15"]["reference"][str(res)]["boll_dose_m2h"]))
            for res in REFS
        }
        reference_top = {res: top_k(reference[res]) for res in REFS}

        date_row = {
            "n_suns": len(path),
            "noon_hour": path[noon_i].hour,
            "noon_index": noon_i,
            "candidates": {},
        }
        for n_dirs in list(N_SET) + [len(path)]:
            label = "full" if n_dirs == len(path) else f"N{n_dirs}"
            if label in date_row["candidates"]:
                continue
            indices = select_indices(len(path), n_dirs, noon_i)
            candidate = per_dir[indices].sum(axis=0)
            selected = top_k(candidate)
            evaluations = {}
            for res in REFS:
                result = evaluate(selected, reference[res])
                evaluations[str(res)] = result
                payload["rows"].append({
                    "case": label,
                    "date": date,
                    "reference_res": res,
                    "n_dirs": int(len(indices)),
                    "top_k": TOP_K,
                    **result,
                })
            date_row["candidates"][label] = {
                "n_dirs": int(len(indices)),
                "indices": [int(i) for i in indices],
                "hours": [path[i].hour for i in indices],
                "evaluations": evaluations,
            }
        payload["dates"][date] = date_row
        print(f"== {date}: {len(path)} suns, noon {path[noon_i].hour:.2f} h")
        for label in [f"N{n}" for n in N_SET] + ["full"]:
            cand = date_row["candidates"].get(label)
            if not cand:
                continue
            a = cand["evaluations"]["1024"]
            b = cand["evaluations"]["2048"]
            print(f"  {label:>4s}: ref1024 {a['hits']}/{TOP_K} "
                  f"{100*a['coverage']:.1f}% | ref2048 {b['hits']}/{TOP_K} "
                  f"{100*b['coverage']:.1f}%")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
