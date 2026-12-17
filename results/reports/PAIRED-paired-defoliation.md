# Experiment report — Paired defoliation analysis

*Paper:* Table III, §4.4.  
*Data:* [`results/paired/paired.json`](../paired/paired.json), [`results/daily/daily.json`](../daily/daily.json).

> Tables are read from the JSON files above; the JSON is authoritative.

## Purpose

The class-mean increase in boll exposure after defoliation can be skewed by a few bolls. Does the
gain come from the same bolls, how large is the absolute gain, how well is it resolved, and how
concentrated is it?

## Setup

- Date 30 July 2024, 15-minute sun path, topping node 15.
- Working point: 288 px raster; 1024 px and 2048 px Cycles references.
- The intact and defoliated canopies contain the same 210 bolls with identical geometry and total
  boll surface area; the intact set is the denominator.
- Absolute tolerance: four 1024-px reference pixels times the summed clear-sky weight
  (9.541×10⁻⁵ m²·h). A boll is resolved positive if both Δ1024 and Δ2048 exceed this tolerance; the
  per-boll numerical tolerance `max(|Δ288 − Δ1024|, |Δ1024 − Δ2048|)` is a diagnostic.
- Relative gain is auxiliary and is defined only for the 209 bolls with a positive intact dose; one
  boll has zero intact exposure.

## Results

| Quantity | Intact | 60% defoliated | Change |
|---|---:|---:|---:|
| Canopy total (m²·h) | 4.844 | 4.042 | −16.6% |
| Exposure per unit boll area (h) | 0.6913 | 0.7886 | +14.1% |

| Paired absolute gain | per area (h) | per boll (m²·h) |
|---|---:|---:|
| Median | 0.0153 | 2.20×10⁻⁴ |
| P25 | 0.0000 | 0 |
| P75 | 0.1352 | 2.08×10⁻³ |
| 288 px positive-gain bolls | 114 / 210 (54.3%) | — |

| Paired relative gain (auxiliary) | Value |
|---|---:|
| Median | +2.5% |
| P25 / P75 | +0.0% / +38.1% |
| Positive among 209 positive-baseline bolls | 54.5% |
| Reference-side median | +2.9% |

| Per-boll error | Intact | 60% defoliated |
|---|---:|---:|
| Working-point WAPE (288 vs 1024) | 0.56% | 0.50% |
| Working-point relative P95 | 8.5% | 6.5% |
| 1024 vs 2048 reference WAPE | 0.073% | 0.069% |
| 1024 vs 2048 reference P95 | 1.4% | 0.8% |

- Resolved positive bolls at both references: **108/210 = 51.4%** (positive-baseline denominator:
  108/209 = 51.7%). The 288 px sign agrees with the 1024 and 2048 px references on 209/210 and
  202/210 bolls; all 114 288 px positive bolls are positive at both references.
- Negative paired differences: 0 in the raster, 1 at 1024 px (minimum −4.6×10⁻⁷ m²·h), and 3 at
  2048 px (minimum −1.3×10⁻⁷ m²·h); these are far below the per-boll tolerance.
- Concentration of positive gain: the top 21 bolls (top decile) contribute 42.2% of the total
  positive gain at the 288 px working point and 42.2% at each reference resolution; the top 42
  contribute 70.3%; the Gini coefficient is 0.454. Of the 210 bolls, 96 have zero gain.

## Conclusion

- The boll set and total boll surface area are identical between the canopies, so the class-mean
  +14.1% is not a denominator or organ-replacement effect.
- The median absolute gain is only 0.0153 h per unit boll area (P25 0, P75 0.1352 h); the relative
  median +2.5% is larger because low-baseline bolls amplify relative change, and it is reported as
  an auxiliary value.
- About 51% of bolls have a resolved positive gain at both references; the gain is concentrated in
  the top decile.
  The whole class-mean is therefore not representative of a typical boll.

## Limitations

- Only 30 July, topping node 15, and two canopies; the 30 September robustness report is separate.
- The identical boll geometry is a property of this rule-based model, not a field observation.
- No neighbor rows or periodic boundary are included; bolls share a canopy so the bootstrap interval
  is descriptive, not an independent-replicate interval.

## Reproduction

```bash
python tools/run_daily_benchmark.py
python tools/analyze_paired.py
python tools/make_paired_table.py   # writes results/paired/table3.csv and table3.tex
```
