"""R3: can one noon snapshot select the same high-gain bolls as the full day?

The task is fixed in advance: among the 210 bolls, select 21 and score the
selection against the full-day defoliation gain at the 1024- and 2048-px
references.  Two headline quantities are reported per date:

* hits: how many of the selected bolls are in the reference top 21;
* coverage: share of the reference's total positive gain carried by the
  selected bolls.

Candidates are the full-day 288-px solution, the noon snapshot at 288 / 1024 /
2048 px, and a fixed early/noon/late three-frame baseline.  Ties are always
broken by ascending boll index.

    python tools/analyze_snapshot.py

Writes `results/snapshot/snapshot.json`.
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
DATES = [
    ("2024-07-30", ROOT / "results" / "daily" / "daily.json"),
    ("2024-09-30", ROOT / "results" / "robustness" / "daily_2024-09-30.json"),
]
OUT = ROOT / "results" / "snapshot" / "snapshot.json"
TOP_K = 21
REFS = (1024, 2048)


def tag(s: solar.Sun) -> str:
    return f"id_s{s.elev:04.1f}_a{s.az:05.1f}"


def top_k(v: np.ndarray, k: int = TOP_K) -> np.ndarray:
    v = np.asarray(v, float)
    return np.lexsort((np.arange(len(v)), -v))[:k]


def evaluate(selected: np.ndarray, reference: np.ndarray) -> dict:
    """Hits and gain coverage against the reference top-21 selection."""
    ref_top = top_k(reference)
    hits = len(set(selected.tolist()) & set(ref_top.tolist()))
    positive = np.maximum(reference, 0.0)
    coverage = float(positive[selected].sum() / max(positive.sum(), 1e-12))
    return {
        "hits": int(hits),
        "coverage": round(coverage, 6),
        "selected_reference_gain_sum_m2h": round(float(reference[selected].sum()), 8),
        "reference_positive_gain_sum_m2h": round(float(positive.sum()), 8),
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
    if not np.allclose(samples["d0_t15"].area[boll["d0_t15"]],
                       samples["d60_t15"].area[boll["d60_t15"]]):
        raise SystemExit("boll areas differ between the paired canopies")

    payload = experiments.envelope("snapshot", cfg)
    payload.update({
        "experiment": "snapshot",
        "task": "select the 21 bolls with the largest full-day defoliation gain",
        "top_k": TOP_K,
        "ranking_quantity": "DeltaD = D_defol - D_intact (m2*h), descending; "
                            "ties by ascending boll index",
        "coverage_definition": "sum of positive reference gains of selected bolls / "
                               "sum of positive reference gains over all bolls",
        "frame_rule": "first, solar-noon, last sampled direction on the 15-min sun "
                      "path above 3 degrees; identical rule on both dates",
        "dates": {},
        "rows": [],
    })

    for date, daily_path in DATES:
        daily = json.loads(Path(daily_path).read_text(encoding="utf-8"))
        if daily["date"] != date:
            raise SystemExit(f"date mismatch in {daily_path}: {daily['date']}")
        cases = {c["id"]: c for c in daily["cases"]}
        path = solar.sun_path(date, site, step_min=15)
        weights = np.array([budget.beam_weight(s.elev, "clearsky") * s.weight_h
                            for s in path])
        noon_hour, _ = solar.solar_noon(date, site)
        noon_i = int(np.argmin([abs(s.hour - noon_hour) for s in path]))
        frames = [0, noon_i, len(path) - 1]

        date_row = {
            "date": date,
            "n_suns": len(path),
            "noon_hour": path[noon_i].hour,
            "noon_elev": round(path[noon_i].elev, 2),
            "n_bolls": int(len(boll["d0_t15"])),
            "evaluations": {},
        }

        # Per-direction reference areas, decoded from the date-scoped ID renders.
        matrices = {}
        for res in REFS:
            A = {}
            for case_id in ("d0_t15", "d60_t15"):
                base = ROOT / "out" / "daily" / date / "id" / case_id / f"r{res}"
                A[case_id] = np.array([
                    validate.organ_areas(base / (tag(s) + ".png"), extent,
                                         len(samples[case_id].organs))
                    for s in path])
            matrices[res] = A
            D0 = A["d0_t15"][:, boll["d0_t15"]].T @ weights
            D60 = A["d60_t15"][:, boll["d60_t15"]].T @ weights
            delta_ref = D60 - D0
            # Provenance check: the decoded reference must equal the JSON doses.
            js = (np.asarray(cases["d60_t15"]["reference"][str(res)]["boll_dose_m2h"])
                  - np.asarray(cases["d0_t15"]["reference"][str(res)]["boll_dose_m2h"]))
            if not np.allclose(delta_ref, js, atol=1e-6):
                raise SystemExit(
                    f"decoded reference disagrees with JSON: {date} r{res} "
                    f"max={np.abs(delta_ref - js).max():.3e}")
            date_row[f"reference_{res}_matches_json"] = True

        def snapshot(res: int, indices: list[int]):
            A = matrices[res]
            return sum((A["d60_t15"][i, boll["d60_t15"]]
                        - A["d0_t15"][i, boll["d0_t15"]]) * weights[i]
                       for i in indices)

        def raster_snapshot(indices: list[int]):
            """288-px directional areas are not stored; recompute the few poses."""
            per_case = {}
            for case_id in ("d0_t15", "d60_t15"):
                sample = samples[case_id]
                per_case[case_id] = np.array([
                    budget.beam_area(sample, path[i].elev, path[i].az, res=288,
                                     extent_m=extent) for i in indices])
            return sum((per_case["d60_t15"][k, boll["d60_t15"]]
                        - per_case["d0_t15"][k, boll["d0_t15"]]) * weights[i]
                       for k, i in enumerate(indices))

        raster_delta = (np.asarray(cases["d60_t15"]["raster"]["288"]["boll_dose_m2h"])
                        - np.asarray(cases["d0_t15"]["raster"]["288"]["boll_dose_m2h"]))
        noon_288 = raster_snapshot([noon_i])
        three_288 = raster_snapshot(frames)

        candidates = {
            "full_day_288": raster_delta,
            "noon_288": noon_288,
            "three_frame_288": three_288,
        }
        for res in REFS:
            candidates[f"noon_{res}"] = snapshot(res, [noon_i])
            candidates[f"three_frame_{res}"] = snapshot(res, frames)
            candidates[f"full_day_{res}"] = snapshot(res, list(range(len(path))))

        reference_deltas = {
            res: snapshot(res, list(range(len(path)))) for res in REFS
        }
        date_row["reference_top_decile_overlap_1024_2048"] = len(
            set(top_k(reference_deltas[1024]).tolist())
            & set(top_k(reference_deltas[2048]).tolist()))

        for ref in REFS:
            reference = reference_deltas[ref]
            for method, values in candidates.items():
                selected = top_k(values)
                result = evaluate(selected, reference)
                date_row["evaluations"].setdefault(f"ref{ref}", {})[method] = result
                payload["rows"].append({
                    "case": f"ref{ref}_{method}",
                    "date": date,
                    "reference_res": ref,
                    "method": method,
                    "top_k": TOP_K,
                    **result,
                })

        payload["dates"][date] = date_row
        print(f"{date}: noon {path[noon_i].hour:.2f} h, "
              f"ref top-21 overlap 1024/2048 = "
              f"{date_row['reference_top_decile_overlap_1024_2048']}")
        for ref in REFS:
            ev = date_row["evaluations"][f"ref{ref}"]
            print(f"  ref{ref}: " + ", ".join(
                f"{m} {ev[m]['hits']}/21 ({100*ev[m]['coverage']:.1f}%)"
                for m in ("full_day_288", "noon_288", "noon_1024", "noon_2048",
                          "three_frame_1024")))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"-> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
