# Experiment report — 30 September paired-defoliation robustness

*Paper:* §4.4, supplement Table S15.  
*Data:* [`results/robustness/daily_2024-09-30.json`](../robustness/daily_2024-09-30.json),
[`results/robustness/paired_2024-09-30.json`](../robustness/paired_2024-09-30.json).

> Tables are read from the JSON files above; the JSON is authoritative.

## Purpose

Is the 30 July paired-gain heterogeneity specific to one snapshot? The same intact/defoliated
canopies are re-run on the 30 September low-sun date with the same per-boll error definitions.

## Setup

- 30 September 2024, 15-minute sun path, topping node 15.
- 288 px raster; 1024 px and 2048 px Cycles references.
- Same 210 bolls and identical geometry/area in the two canopies; 4 intact baseline bolls have zero
  exposure.

## Results

| Quantity | 30 July | 30 September |
|---|---:|---:|
| Exposure per unit boll area change | +14.1% | +27.2% |
| Absolute gain median (h) | 0.0153 | 0.0077 |
| Absolute gain P25 / P75 (h) | 0.0000 / 0.1352 | 0.0000 / 0.1017 |
| Relative gain median | +2.5% | +4.0% |
| Resolved positive bolls (both references) | 108/210 (51.4%) | 110/210 (52.4%) |
| 288 px positive-gain bolls | 114/210 (54.3%) | 121/210 (57.6%) |
| Top-decile positive-gain share | 42.2% | 61.4% |
| Positive-gain Gini | 0.454 | 0.623 |

Resolved positive uses the 4-pixel absolute daily-dose tolerance at both the 1024 and 2048 px
references. The 288 px sign agrees with the 1024/2048 px references on 209/210 and 202/210 bolls on
30 July, and on 207/210 for both references on 30 September. The top-decile share is unchanged at
42.2%/42.2%/42.2% (30 July) and 61.4%/61.4%/61.4% (30 September) for the 288/1024/2048 px solutions.

On 30 September, the boll-class working-point WAPE was 0.55% / 0.51% (1024 px reference) and the
per-boll reference-convergence WAPE was 0.093% / 0.088%. Negative paired differences were 0 in the
raster and 0 at 1024 px (2 tiny negative values at 2048 px, minimum −1×10⁻⁷ m²·h).

## Conclusion

- The 30 September result keeps the same direction (class-mean rise with a smaller median absolute
  gain), a comparable resolved-positive fraction (52.4% versus 51.4% on 30 July), and even stronger
  concentration (top decile 61.4% of positive gain).
- Low-sun geometry does not overturn the claim that class-level summaries mask boll-level
  heterogeneity; the magnitude and concentration vary with date.

## Limitations

- One extra date only; no full-season per-boll analysis.
- Both dates share the same rule-based 2×7 geometry and viewport boundary.
- The reference remains a one-spp first-hit render; the per-boll tolerance is defined in the paired
  report.

## Reproduction

```bash
python tools/run_daily_benchmark.py --config configs/daily_robustness_0930.yaml \
  --out results/robustness/daily_2024-09-30.json --raster-repeat 1 --reference-repeat 1
python tools/analyze_paired.py --daily results/robustness/daily_2024-09-30.json \
  --out results/robustness/paired_2024-09-30.json --experiment paired_0930
```
