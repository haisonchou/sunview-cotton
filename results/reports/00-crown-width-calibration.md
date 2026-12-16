# Experiment report — Crown-width calibration

*Paper:* §3.1.  
*Data:* [`results/calib/width.json`](../calib/width.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

Calibrate the canopy half-width to the observed row closure in the 30 July images (the inter-row gap
disappears), while keeping leaf area fixed: LAI is set by dry matter and SLA.

## Method

Only `branch_len` (the fruit-branch length) is varied. The other settings stay at `tt=1250 °C·d`,
18 plants/m², and topping at node 15. The row spacing is 0.76 m, so a half-width of 0.38 m reaches the
neighbouring row; 0.30–0.37 m is treated as the conservative interval. `r_cross` is the cross-row
half-width and `closure` is the fraction of the 0.76 m row spacing covered by the canopy. The sweep in
the table uses `internode_len=0.045`; the batch twin then uses 0.0425 m, which returns the plant
height to about 0.79 m (observed 0.78 m).

| branch_len (m) | r_cross (m) | closure | LAI | height (m) | Top/bottom @69° | Top/bottom @15° |
|---|---|---|---|---|---|---|
| 0.055 | 0.257 | 0.68 | 3.85 | 0.775 | 13.36 | 1.29 |
| 0.070 | 0.295 | 0.78 | 3.85 | 0.794 | 12.57 | 1.11 |
| 0.085 | 0.334 | 0.88 | 3.85 | 0.818 | 12.51 | 0.96 |
| 0.100 | 0.372 | 0.98 | 3.85 | 0.843 | 23.63 | 1.48 |
| 0.115 | 0.411 | 1.08 | 3.85 | 0.867 | 19.39 | 1.46 |

## Results and conclusion

- `branch_len=0.085` gives a half-width of **0.334 m** and closure **0.88**, inside the conservative
  interval.
- Reducing `internode_len` from 0.045 to 0.0425 m returns the height to about 0.79 m (observed 0.78 m).
- As an independent check, the median crown r95 of 176 real Crops3D cotton scans is **0.321 m**, 4%
  below the calibrated half-width.

## Limitations

- Only one scalar—row closure—constrains the calibration; no crown-width profile is used.
- One cultivar and one density treatment are covered.
- The scanned plants are taller (median height 1.04 m) and are not mixed with the model calibration.

## Reproduction and artifacts

This review copy provides the calibrated results as artifacts. The calibration and scan drivers are
internal and are not included.

- [`results/calib/width.json`](../calib/width.json)
- [`results/scans/profiles.json`](../scans/profiles.json)
- Data sources and licenses: [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md)
