# Experiment report — Time-step and low-sun sensitivity

*Paper:* §4.1, supplement Table S15.  
*Data:* [`results/daily_sens/sensitivity.json`](../daily_sens/sensitivity.json).

> Tables are read from the JSON file above; the JSON is authoritative.

## Purpose

How sensitive is the daily-integral result to the 15-minute integration step, and does a late-season
low-sun day cause a failure?

## Setup

- Same 288 px / 1.8 m framing and 1024 px Cycles reference as the main daily benchmark.
- 30 July 2024 at 5, 15 and 30-minute steps; 30 September 2024 at 15 minutes.
- Cases `d0_t15` and `d60_t15`; no timing repetitions are used for this sensitivity table.

## Results

| Date | Step (min) | Case | Sun positions | WAPE (%) | Total ratio | Lowest-decile boll miss (%) |
|---|---:|---|---:|---:|---:|---:|
| 2024-07-30 | 5 | `d0_t15` | 167 | 0.40 | 1.0000 | 4.8 |
| 2024-07-30 | 5 | `d60_t15` | 167 | 0.44 | 0.9994 | 4.8 |
| 2024-07-30 | 15 | `d0_t15` | 55 | 0.68 | 1.0000 | 4.8 |
| 2024-07-30 | 15 | `d60_t15` | 55 | 0.71 | 0.9999 | 4.8 |
| 2024-07-30 | 30 | `d0_t15` | 28 | 0.94 | 1.0001 | 4.8 |
| 2024-07-30 | 30 | `d60_t15` | 28 | 1.02 | 0.9996 | 4.8 |
| 2024-09-30 | 15 | `d0_t15` | 45 | 0.86 | 1.0000 | 4.8 |
| 2024-09-30 | 15 | `d60_t15` | 45 | 1.00 | 1.0002 | 0.0 |

## Conclusion

- On 30 July, the daily WAPE increases as the step is coarsened (0.40/0.44% at 5 min, 0.68/0.71% at
  15 min, 0.94/1.02% at 30 min). The 15-minute working point remains in the same error range.
- The 30 September low-sun day gives 0.86/1.00% WAPE at 15 minutes; it does not show an
  order-of-magnitude failure.
- The lowest-decile boll miss rate is 4.8% at the 15-minute working point, consistent with the main
  daily benchmark.

## Limitations

- Only one late-season date and one step for it; date and step are not separated there.
- The reference is still a 1024 px, 1-spp first-hit Cycles image.
- The low-decile boll metric covers only the lowest 10% of reference daily boll exposure.

## Reproduction

```bash
python tools/run_daily_sensitivity.py
```
