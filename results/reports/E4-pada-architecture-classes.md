# Experiment report — E4: PADA architecture classes and boll exposure

*Paper:* §4.6, Supplementary Fig. S4.  
*Data:* [`results/e4/e4.json`](../e4/e4.json), [`results/e4/spread.json`](../e4/spread.json).

> Review-copy report. Tables are rounded from the JSON files above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

The PADA phenotyping framework places a cotton plant in one of nine architecture classes using two
angles, α and β. Do these class names constrain the light exposure of a canopy?

## Setup

- 27 canopies form a 3 × 3 × 3 design over a linear branch-length gradient (`branch_len_grad`), a
  mid-canopy branch-length bulge (`branch_len_bulge`) and a branch-angle gradient
  (`branch_angle_grad`).
- The base remains the calibrated canopy with `branch_len=0.085`. The three gradients are zero by
  default, so E1–E3 are unaffected.
- Date: 30 July 2024, 30-minute sun path; beam 256 px / 1.6 m.
- The two PADA angles define the architecture classes; the numerical experiment itself uses only the
  simulated geometry. See `clb/pada.py` for the region implementation.

## Results

The column definitions are the same as in the other reports: boll and leaf exposures are
area-weighted per-area values (h). The median within-region spread refers to the six multi-canopy
regions; the two single-canopy regions are listed in the table but have no spread.

| Case | α (°) | β (°) | Region | Boll exposure (h) | Leaf exposure (h) |
|---|---|---|---|---|---|
| gm50_bm50_am15 | −49.0 | +17.1 | narrows_down | 0.585 | 1.017 |
| gm50_bm50_ap00 | −39.9 | +13.4 | narrows_down | 0.619 | 1.034 |
| gm50_bm50_ap15 | −30.9 | +11.3 | narrows_down | 0.666 | 1.063 |
| gm50_bp00_am15 | −23.2 | +21.7 | narrows_down | 0.606 | 1.136 |
| gm50_bp00_ap00 | −16.7 | +18.0 | narrows_down | 0.672 | 1.120 |
| gm50_bp00_ap15 | −10.0 | +15.5 | narrows_down | 0.704 | 1.099 |
| gm50_bp50_am15 | +26.8 | +24.0 | widest_mid | 0.674 | 0.890 |
| gm50_bp50_ap00 | +28.6 | +21.5 | widest_mid | 0.705 | 0.923 |
| gm50_bp50_ap15 | +30.8 | +19.9 | widest_mid | 0.729 | 0.941 |
| gp00_bm50_am15 | −44.4 | +4.0 | flare_top | 0.580 | 0.975 |
| gp00_bm50_ap00 | −36.2 | +1.3 | flare_top | 0.623 | 1.053 |
| gp00_bm50_ap15 | −28.2 | +0.0 | flare_top | 0.693 | 1.061 |
| gp00_bp00_am15 | −2.8 | +5.0 | taper_bottom | 0.610 | 0.990 |
| gp00_bp00_ap00 | +0.3 | +1.0 | straight | 0.693 | 1.030 |
| gp00_bp00_ap15 | +3.8 | −1.5 | straight | 0.776 | 1.024 |
| gp00_bp50_am15 | +5.9 | +4.9 | taper_top | 0.672 | 1.003 |
| gp00_bp50_ap00 | +33.4 | +16.7 | widest_mid | 0.727 | 1.036 |
| gp00_bp50_ap15 | +27.2 | +5.6 | widest_mid | 0.769 | 1.050 |
| gp50_bm50_am15 | −36.9 | −13.0 | narrow_mid | 0.436 | 1.023 |
| gp50_bm50_ap00 | −30.5 | −15.2 | narrow_mid | 0.499 | 1.044 |
| gp50_bm50_ap15 | −24.1 | −15.9 | narrow_mid | 0.566 | 1.070 |
| gp50_bp00_am15 | +12.8 | −16.3 | widens_down | 0.498 | 0.825 |
| gp50_bp00_ap00 | +13.7 | −21.7 | widens_down | 0.557 | 0.900 |
| gp50_bp00_ap15 | +14.7 | −25.0 | widens_down | 0.598 | 0.947 |
| gp50_bp50_am15 | −6.8 | −22.8 | narrow_mid | 0.638 | 1.001 |
| gp50_bp50_ap00 | +26.4 | −22.0 | widens_down | 0.711 | 1.099 |
| gp50_bp50_ap15 | +28.8 | −15.7 | widens_down | 0.756 | 1.119 |

### Regional summary

| Region | n | Mean boll exposure (h) | Spread (h) |
|---|---|---|---|
| narrows_down | 6 | 0.642 | 0.119 |
| widest_mid | 5 | 0.721 | 0.096 |
| widens_down | 5 | 0.624 | 0.258 |
| narrow_mid | 4 | 0.535 | 0.202 |
| flare_top | 3 | 0.632 | 0.113 |
| straight | 2 | 0.735 | 0.083 |
| taper_bottom | 1 | 0.610 | — |
| taper_top | 1 | 0.672 | — |

## Conclusion

- The 27 canopies cover **8 of 9** regions; `flare_bottom` has no member.
- The range of regional means is **0.20 h**, while the within-region spread has a median of **0.12 h**
  over the six multi-canopy regions and a maximum of **0.26 h**. The spread inside a name is
  comparable to the difference between names: architecture names do not determine boll exposure.
- Against the real scans (Crops3D; 176 scans, of which 166 have usable boll tips), the grid spans
  2.4× the real central 90% in α and 1.5× in β, and 95.2% of the 166 scans with usable α/β lie inside
  the grid. A wider design can only enlarge between-class differences, so the within- ≥ between-region
  result is conservative.

## Limitations

- 27 points are insufficient to fit a response surface; one day and one density are used.
- The real α/β values are inferred from boll positions, since the scans have no organ labels; the
  twin's definition uses fruit-branch tips and differs slightly.
- The region names follow the PADA framework; the geometric partition is implemented in `clb/pada.py`
  and the names are not inputs to any numerical result.
- The 2.4×/1.5× grid ratios compare design spans with the central 90% of the scan distribution.

## Reproduction and artifacts

E4 is provided as an artifact-only result in this review copy; the internal batch driver is not
included.

- [`results/e4/e4.json`](../e4/e4.json)
- [`results/e4/spread.json`](../e4/spread.json)
- [`docs/figs/fig_pada.pdf`](../../docs/figs/fig_pada.pdf) (Supplementary Fig. S4)
- Data sources and licenses: [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md)
