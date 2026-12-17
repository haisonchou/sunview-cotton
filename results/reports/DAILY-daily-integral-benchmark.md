# Experiment report — Daily-integral benchmark

*Paper:* Fig. 3, §4.1.  
*Data:* [`results/daily/daily.json`](../daily/daily.json).

> Tables are read from the JSON file above; the JSON is authoritative.

## Purpose

The paper's main output is per-organ daily exposure, while the E5 comparison is for instantaneous
visible projected area. How accurate is the full-day integral against a first-hit ray-traced
reference on the same geometry, viewport and clear-sky weights?

## Setup

- 30 July 2024, 15-minute steps above 3° elevation: 55 solar positions.
- Canopies `d0_t15` (intact) and `d60_t15` (60% leaf-organ defoliation), 288 px raster over 1.8 m.
- Reference: one-spp, no-bounce Cycles organ-ID render at every position, 1024 px and 2048 px.
- The raster repeats the whole day three times per resolution; the Cycles batch is one process per
  day, with startup/scene loading reported separately from per-position rendering.

## Results (against the 1024 px reference)

| Case | Raster px | WAPE (%) | Total ratio | Median relative error (%) | P95 relative error (%) | Lowest-decile boll miss (%) |
|---|---:|---:|---:|---:|---:|---:|
| `d0_t15` | 128 | 12.62 | 1.0118 | 16.43 | 100.00 | 9.5 |
| `d0_t15` | 192 | 2.04 | 1.0007 | 3.06 | 43.80 | 4.8 |
| `d0_t15` | 256 | 0.82 | 1.0000 | 1.27 | 12.25 | 4.8 |
| `d0_t15` | 288 | 0.68 | 1.0000 | 1.03 | 11.20 | 4.8 |
| `d0_t15` | 384 | 0.41 | 1.0000 | 0.69 | 7.17 | 4.8 |
| `d0_t15` | 512 | 0.32 | 1.0000 | 0.52 | 6.91 | 0.0 |
| `d60_t15` | 128 | 16.06 | 1.0549 | 50.37 | 100.00 | 9.5 |
| `d60_t15` | 192 | 2.26 | 1.0065 | 4.13 | 41.80 | 4.8 |
| `d60_t15` | 256 | 0.83 | 0.9996 | 1.38 | 12.10 | 4.8 |
| `d60_t15` | 288 | 0.71 | 0.9999 | 1.13 | 10.80 | 4.8 |
| `d60_t15` | 384 | 0.45 | 1.0004 | 0.73 | 7.17 | 4.8 |
| `d60_t15` | 512 | 0.36 | 1.0006 | 0.63 | 6.95 | 0.0 |

The 2048 px reference changes the daily total by less than 0.02% relative to 1024 px. WAPE in the
table is over all organs; the boll-class WAPE and P95 are reported in the paired report. The
lowest-decile miss column is the fraction of bolls in the lowest 10% of reference daily exposure
with zero raster daily exposure; at 288 px this is 1 of 21 bolls in each canopy (4.8%).

## Timing

The JSON records three whole-day raster repeats per resolution and three Cycles batch repeats per
reference resolution, with process startup and scene loading separated from per-position rendering.
The environment showed substantial run-to-run timing variance. The batch comparison did not produce a
stable raster speed advantage, so the paper reports no speed-up; the full timing table and repeat
ranges are in the supplementary PDF (Table S14).

## Conclusion

- At the 288 px working point the all-organ daily-integral WAPE is 0.68% (intact) and 0.71%
  (60% defoliated), far below the instantaneous E5 error; the two quantities are not interchangeable.
- The 1024-to-2048 px reference check changes the daily total by less than 0.02%; the boll-class
  WAPE is 0.56% / 0.50% with P95 8.5% / 6.5% (paired report).
- Lowest-decile bolls have a 1/21 zero-exposure miss at 288 px; the smallest organs are still the
  main source of tail error.
- Timing boundaries are reported separately; no speed-up is claimed.

## Limitations

- One date, two canopies; the 30 September low-sun and time-step checks are in the separate
  sensitivity report.
- The reference is still 1-spp first-hit visibility, not continuous ground truth.
- Timing was measured on one machine and the observed variance limits conclusions from a single run.

## Reproduction

```bash
python tools/run_daily_benchmark.py
python tools/analyze_paired.py
```
