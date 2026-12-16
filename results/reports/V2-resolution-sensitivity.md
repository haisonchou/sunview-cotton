# Experiment report — V2: Resolution-sensitivity check

*Paper:* Limitations; supplement Table S13.  
*Data:* [`results/v2/sensitivity.json`](../v2/sensitivity.json) and the companion JSON files under
[`results/v2/`](../v2/).

> Human-readable report for the review copy. Tables are rounded from the JSON files above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

Do the conclusions of E1, E3 and E8 survive a 512-px rerun, and do the projection extents cover the
canopy? This is a sensitivity check, not a replacement for the official result settings.

## Setup

- Official settings: E1/E2 256 px / 1.6 m; E8 160 px / 1.6 m; E3 288 px / 1.8 m. E3 was moved from
  256 px / 1.6 m to 288 px / 1.8 m to keep the 6.25 mm pitch while covering the topping-18 projection.
- Rerun at 512 px with the same geometry, sun path and time step.
- Projection-boundary checks:

| Configuration | Half-extent (m) | Max absolute projection (m) | Fits | Checked | Over |
|---|---|---|---|---|---|
| E1 | 0.8 | 0.7381 | yes | — | — |
| E3 | 0.9 | 0.8391 | yes | 55 sun positions | 0 |
| E8 | 0.8 | 0.7707 | yes | 36 days | — |
| E3, legacy extent | 0.8 | 0.8391 | no | 55 sun positions | 8 |

The legacy E3 1.6 m extent clipped the worst case `d0_t18` at 8 of 55 sun positions; the official E3
configuration was therefore widened to 1.8 m.

## Results

### E1 at 15°, base canopy

| Setting | Peak band (m) | Peak fraction | Top-band fraction | Bottom-band fraction |
|---|---|---|---|---|
| 256 px | [0.1, 0.2] | 0.3629 | 0.3269 | 0.2182 |
| 512 px | [0.1, 0.2] | 0.3605 | 0.3259 | 0.2162 |

### E3 defoliation contrast, 30 July, topping at node 15

| Case | Setting | Total exposure (m²·h) | Leaf exposure per m² (h) | Boll exposure per m² (h) |
|---|---|---|---|---|
| d0_t15 | 288 px / 1.8 m | 4.844 | 1.0258 | 0.6913 |
| d0_t15 | 512 px / 1.8 m | 4.844 | 1.0254 | 0.6919 |
| d60_t15 | 288 px / 1.8 m | 4.042 | 1.6120 | 0.7886 |
| d60_t15 | 512 px / 1.8 m | 4.039 | 1.6103 | 0.7895 |

Relative change for d60 vs d0:

| Setting | Canopy total | Leaf per m² | Boll per m² |
|---|---|---|---|
| 288 px / 1.8 m | −16.56% | +57.15% | +14.07% |
| 512 px / 1.8 m | −16.62% | +57.04% | +14.11% |

### E8 season metrics

| Scenario | Setting | Season boll (h·d) | Low-sun share (%) | Last-30-day share (%) | Boll vs base (%) |
|---|---|---|---|---|---|
| base | 160 px | 70.47 | 22.72 | 19.51 | +0.00 |
| base | 512 px | 74.90 | 22.07 | 19.02 | +0.00 |
| defol_aug15 | 160 px | 75.10 | 23.66 | 22.30 | +6.57 |
| defol_aug15 | 512 px | 79.45 | 22.99 | 21.65 | +6.07 |
| defol_sep01 | 160 px | 73.47 | 23.40 | 22.79 | +4.26 |
| defol_sep01 | 512 px | 77.85 | 22.74 | 22.09 | +3.95 |

## Conclusion

- **E1:** The 15° peak band remains [0.1, 0.2] m. The peak fraction changes 0.3629 → 0.3605, and the
  top-band fraction 0.3269 → 0.3259 (a 3.6 → 3.5 percentage-point difference).
- **E3:** The relative change after 60% defoliation is stable in direction and magnitude:
  canopy total −16.56% → −16.62%, leaf per m² +57.15% → +57.04%, boll per m² +14.07% → +14.11%.
- **E8:** The low-sun share changes 22.7% → 22.1% and the last-30-day share 19.5% → 19.0% at 512 px.
  The relative gains from defoliation on 15 August and 1 September are +6.6%/+4.3% at the official
  resolution and +6.1%/+3.9% at 512 px. The direction is unchanged. The absolute season boll total is
  6.3% higher at 512 px because the finer raster retains more small boll area; the paper's
  share-based and relative claims do not depend on this absolute total.
- The projection-boundary correction for E3 is part of the official configuration. E1, E3 and E8 use
  their original official resolutions; 512 px is reported only as a sensitivity check.

## Limitations

- Only one alternative resolution is tested for these cases; this is not a full convergence study.
- The absolute seasonal boll total is resolution-sensitive, as shown for E8.
- The V2 checks cover the three cases listed above, not every experiment.

## Reproduction and artifacts

The resolution-sensitivity driver is internal and is not included. The review copy provides the
result files.

- [`results/v2/e1_res512.json`](../v2/e1_res512.json)
- [`results/v2/e3_res512.json`](../v2/e3_res512.json)
- [`results/v2/e8_res512.json`](../v2/e8_res512.json)
- [`results/v2/sensitivity.json`](../v2/sensitivity.json)
- [`results/v2/e3_legacy_256.json`](../v2/e3_legacy_256.json)
- [`supplement/ICME2027_supplement.pdf`](../../supplement/ICME2027_supplement.pdf) (Table S13)
