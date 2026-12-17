# Experiment report — R1 (E6): Real-scan geometry anchors

*Paper:* §4.5, Supplementary Fig. S4.  
*Data:* [`results/scans/profiles.json`](../scans/profiles.json),
[`results/scans/pada.json`](../scans/pada.json).

> Review-copy report. Tables are rounded from the JSON files above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

Use real 3D scans as an external anchor: is the twin's crown scale plausible, and where do real plants
fall in the (α, β) plane used by E4?

## Data

- Crops3D (Zhu et al., 2024), licensed CC BY 4.0: 176 mature cotton point clouds, roughly
  0.2–0.66 million points per plant with RGB.
- The scans are of senescent plants (white lint and brown leaves), not the green canopies of E1–E3.
  The comparison is therefore a shape/scale check, not a phenology-matched validation.
- Only derived statistics are included; the point clouds are not redistributed. See
  [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md).

## Method

1. Derive height, crown r95 and a normalized vertical point-density profile from each point cloud.
2. Extract white, low-saturation clusters (voxel connected components), interpret their positions as
   boll tips, and use the radial distance from the stem axis as the fruit-branch horizontal distance
   (FBHD).
3. Compute the two PADA angles from the FBHD values of the top, middle and bottom thirds, and compare
   with the twin using the same definitions.

## Results

| Quantity | Real scans | Twin |
|---|---|---|
| Crown r95 median (m) | 0.321 (176 scans) | 0.334 |
| Plant height median (m) | 1.04 | 0.78 |
| α median, 5–95% (°) | +1.9, −15.0 to +19.6 (166 scans) | grid −49 to +34 |
| β median, 5–95% (°) | +1.3, −11.6 to +22.0 (166 scans) | grid −27 to +25 |

## Conclusion

- The median crown scale differs from the twin by **4%** (0.321 vs 0.334 m), an independent check on
  the crown-width calibration.
- Real plants are concentrated within about ±20° in α and β, while the E4 grid deliberately extends to
  about ±50°. The grid is a wider design than the real distribution.
- The width of the grid makes the E4 comparison conservative: a wider design can only increase the
  difference between architecture regions, so "within-region spread ≥ between-region spread" is more
  likely to hold in the real population.

## Limitations

- Phenology differs: the scans are senescent plants, and their median height is 33% greater than the
  twin's. Height differences are not a model-error estimate.
- The scans have no organ labels; boll-tip extraction relies on colour and connected components, and
  dense clusters can merge.
- Point density is not leaf area; the vertical profile compares shape, not absolute leaf area.
- The point clouds are not redistributed; only derived statistics are provided.

## Reproduction and artifacts

The scan-processing drivers are internal and are not included. The review copy provides the derived
summaries.

- [`results/scans/profiles.json`](../scans/profiles.json)
- [`results/scans/pada.json`](../scans/pada.json)
- [`docs/figs/fig_real_twin.pdf`](../../docs/figs/fig_real_twin.pdf) (Supplementary Fig. S4)
- [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md)
