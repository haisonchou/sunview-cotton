# Experiment report — Noon snapshot versus full-day selection

*Paper:* Table III(b), §4.4.  
*Data:* [`results/snapshot/snapshot.json`](../snapshot/snapshot.json), [`results/daily/daily.json`](../daily/daily.json),
[`results/robustness/daily_2024-09-30.json`](../robustness/daily_2024-09-30.json).

> Tables are read from the JSON file above; the JSON is authoritative.

## Purpose

Among the 210 bolls, can a noon snapshot select the same 21 high-gain bolls as the full-day
trajectory? The task is fixed in advance: hit count and reference-gain coverage of the top 21.

## Setup

- Dates: 30 July 2024 (55 sun positions) and 30 September 2024 (45 sun positions), 15-min sun path,
  clear-sky weights.
- Canopies: `d0_t15` / `d60_t15`; the same 210 bolls with identical geometry.
- References: 1024 and 2048 px first-hit Cycles. Ranking is by ΔD = D_defol − D_intact, descending;
  ties are broken by ascending boll index.
- Candidates: full-day 288 px, noon 288/1024/2048 px, a fixed early/noon/late three-frame
  baseline at 288 and 1024 px, and five evenly spaced directions at 288 px.
- Hit count: overlap with the reference top 21. Ranking: per-boll added interception ΔD
  (m²·h), descending; ties by ascending boll index. Coverage: selected bolls' reference positive
  gain divided by the reference positive gain of all bolls.

## Results

| Date | Method | Hits vs 1024 px | Coverage vs 1024 px | Hits vs 2048 px | Coverage vs 2048 px |
|---|---|---:|---:|---:|---:|
| 2024-07-30 | Full-day 288 px | 21/21 | 42.2% | 21/21 | 42.2% |
| 2024-07-30 | Noon 288 px | 8/21 | 31.9% | 8/21 | 31.9% |
| 2024-07-30 | Noon 1024 px | 8/21 | 30.9% | 8/21 | 30.9% |
| 2024-07-30 | Noon 2048 px | 7/21 | 30.7% | 7/21 | 30.6% |
| 2024-07-30 | Three-frame 288 px | 10/21 | 33.1% | 10/21 | 33.1% |
| 2024-07-30 | Five directions 288 px | 18/21 | 41.0% | 18/21 | 41.0% |
| 2024-07-30 | Three-frame 1024 px | 11/21 | 33.3% | 11/21 | 33.3% |
| 2024-09-30 | Full-day 288 px | 21/21 | 61.4% | 21/21 | 61.4% |
| 2024-09-30 | Noon 288 px | 20/21 | 59.1% | 20/21 | 59.1% |
| 2024-09-30 | Noon 1024 px | 21/21 | 61.4% | 21/21 | 61.4% |
| 2024-09-30 | Noon 2048 px | 21/21 | 61.4% | 21/21 | 61.4% |
| 2024-09-30 | Three-frame 288 px | 21/21 | 61.4% | 21/21 | 61.4% |
| 2024-09-30 | Five directions 288 px | 20/21 | 61.2% | 20/21 | 61.2% |
| 2024-09-30 | Three-frame 1024 px | 21/21 | 61.4% | 21/21 | 61.4% |

- The reference top-21 sets at 1024 and 2048 px coincide completely on both dates (21/21).
- Decoded per-direction reference doses reproduce the per-boll daily doses in the daily JSON.
- For every 288-px candidate, hits are identical at 1024 and 2048 px and coverage differs by at most
  0.02 percentage points; [`snapshot_table.csv`](../snapshot/snapshot_table.csv) is the compact
  reproducible table.

## Conclusion

- On 30 July the full day is clearly better than a noon snapshot (21/21 vs 8/21); the fixed
  three-frame baseline recovers only part of the ranking (10/21 at 288 px, 11/21 at 1024 px),
  whereas five evenly spaced directions recover 18/21.
- On 30 September the noon 1024/2048 px snapshot is equivalent to the full day, and the 288 px noon
  snapshot is one boll short; the top-21 selection no longer needs the full trajectory.
- The benefit of full-trajectory sampling differed between the two tested solar paths; this is not
  a universal advantage.

## Limitations

- Only the pre-specified top-21 selection task, two dates and one rule-based geometry.
- The noon position is the sampled direction nearest solar noon; the three-frame baseline uses the
  first, noon and last sampled directions.
- The reference remains a 1024/2048 px, one-spp first-hit render.

## Reproduction

```bash
python tools/analyze_snapshot.py
python tools/make_snapshot_table.py
```

The script needs the ID renders under `out/daily/<date>/`; rerun the daily benchmark first if they
are not present.
