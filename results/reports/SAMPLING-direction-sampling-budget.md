# Experiment report — Direction-sampling budget

*Paper:* Fig. S6, Table S17, §4.4.  
*Data:* [`results/snapshot/sampling_budget.json`](../snapshot/sampling_budget.json),
[`results/daily/daily.json`](../daily/daily.json),
[`results/robustness/daily_2024-09-30.json`](../robustness/daily_2024-09-30.json).

> Tables are read from the JSON file above; the JSON is authoritative.

## Purpose

How many sampled sun directions are needed to preserve the quality of the top-21
high-gain boll selection? This report extends the fixed three-frame comparison to
a direction-count curve.

## Setup

- Dates: 30 July 2024 (55 sun positions) and 30 September 2024 (45 sun positions),
  15-minute sun path, clear-sky weights, 288-px directional rasters.
- Fixed direction rule: N=1 uses the direction nearest solar noon; N=3 is the
  first/noon/last triple; N=2 uses first and last; other N use evenly spaced path
  indices, rounded to the nearest position with duplicates removed, including
  the first and last; paths are above 3° solar elevation.
- N set: 1, 2, 3, 5, 7, 9, 11, 15, 21, 31 and full day.
- Each selected direction contributes ΔD_t = ΔA_t·I_t·Δt (m²·h, Δt=0.25 h).
  Ranking: per-boll added interception ΔD, descending; top 21; ties by ascending
  boll index. Coverage: selected positive reference gain divided by all positive
  reference gain. Score: same-day full-day 1024- and 2048-px references.
- Metrics: hits among the reference top 21 and coverage of the reference positive
  gain.

## Results

| Date | N | directions | hits vs 1024 | coverage vs 1024 |
|---|---|---:|---:|---:|
| 2024-07-30 | N1 | 1 | 8/21 | 31.9% |
| 2024-07-30 | N2 | 2 | 10/21 | 31.9% |
| 2024-07-30 | N3 | 3 | 10/21 | 33.1% |
| 2024-07-30 | N5 | 5 | 18/21 | 41.0% |
| 2024-07-30 | N7 | 7 | 18/21 | 41.4% |
| 2024-07-30 | N9 | 9 | 18/21 | 41.7% |
| 2024-07-30 | N11 | 11 | 19/21 | 41.9% |
| 2024-07-30 | N15 | 15 | 21/21 | 42.2% |
| 2024-07-30 | N21 | 21 | 20/21 | 42.1% |
| 2024-07-30 | N31 | 31 | 21/21 | 42.2% |
| 2024-07-30 | full | 55 | 21/21 | 42.2% |
| 2024-09-30 | N1 | 1 | 20/21 | 59.1% |
| 2024-09-30 | N2 | 2 | 10/21 | 36.4% |
| 2024-09-30 | N3 | 3 | 21/21 | 61.4% |
| 2024-09-30 | N5 | 5 | 20/21 | 61.2% |
| 2024-09-30 | N7 | 7 | 21/21 | 61.4% |
| 2024-09-30 | N9 | 9 | 20/21 | 61.3% |
| 2024-09-30 | N11 | 11 | 21/21 | 61.4% |
| 2024-09-30 | N15 | 15 | 21/21 | 61.4% |
| 2024-09-30 | N21 | 21 | 21/21 | 61.4% |
| 2024-09-30 | N31 | 31 | 21/21 | 61.4% |
| 2024-09-30 | full | 45 | 21/21 | 61.4% |

The 2048-px reference gives the same hits and coverage at the reported
precision for every N.

## Conclusion

- On 30 July, three frames give 10/21 (33.1%) while five evenly spaced
  directions give 18/21 (41.0%); 15 directions reach 21/21 (42.2%). A modest
  number of directions recovers most of the selection quality, but three frames
  do not.
- On 30 September, three directions already match the full-day selection
  (21/21, 61.4%); even one noon direction gives 20/21.
- The curve is not strictly monotone (for example N=21 on 30 July gives 20/21
  because the fixed set of indices changes). The full curve is therefore
  reported rather than a single N.
- The sampling requirement depends on the date and solar elevation; this is not
  a universal statement about any five directions.

## Limitations

- Only the pre-specified top-21 selection task, two dates and one rule-based
  geometry.
- The spacing rule is fixed; different direction sets can change the exact N
  needed.
- The reference remains a 1024/2048 px, one-spp first-hit render; no bootstrap
  interval is reported.

## Reproduction

```bash
python tools/analyze_sampling_budget.py
```

The script recomputes the 288-px directional areas from the configurations; it
does not need the Cycles ID renders.
