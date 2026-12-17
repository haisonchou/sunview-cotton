# Experiment report — E8: Season integration

*Paper:* §4.3, Fig. 6.  
*Data:* [`results/e8/e8.json`](../e8/e8.json), [`results/e8/sens.json`](../e8/sens.json).

> Review-copy report. Tables are rounded from the JSON files above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

E1–E3 sample the season with three snapshots of a fixed canopy. E8 advances the canopy daily along
thermal time and integrates daily exposure, giving a seasonal delivery curve and the relative effect
of early defoliation.

The canopy is rebuilt every 3 days and each sampled day's sun path is integrated with a 150-minute
step; organs are not followed across days. The quantities are therefore area-weighted aggregates for
the boll class, not the lifetime of one individual boll.

## Setup

- Season: 15 June–30 September 2024. Last-30-day window: 1–30 September 2024. Day step: 3 days.
- Sun path step: 150 minutes.
- Thermal time: measured growing degree days (base 12 °C), rescaled so that 15 June is 600 and
  30 September is 1250 °C·d. The 2024 weather record gives a total of 1516.1 °C·d. The record is
  third-party data and is not redistributed; see [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md).
- Beam: 160 px / 1.6 m.
- Scenarios: `base`, 60% defoliation on 15 August, and 60% defoliation on 1 September.

## Results

| Scenario | Season boll exposure (h) | Season leaf exposure (h) | Boll exposure below 30° (%) | Last 30 days, 1–30 Sep (%) | Change in season boll vs base (%) |
|---|---|---|---|---|---|
| base | 70.47 | 124.09 | 22.7 | 19.5 | — |
| defol_aug15 | 75.10 | 139.23 | 23.7 | 22.3 | +6.6 |
| defol_sep01 | 73.47 | 132.38 | 23.4 | 22.8 | +4.3 |

### Sensitivity to the thermal-time axis and window

| Variant | Start | TT₀ → TT₁ (°C·d) | Season boll (h) | Below 30° (%) | Last 30 days (%) | Δ last 30 days (pp) |
|---|---|---|---|---|---|---|
| base | 2024-06-15 | 600 → 1250 | 70.47 | 22.7 | 19.5 | — |
| fast_tt | 2024-06-15 | 600 → 1378 | 70.10 | 22.4 | 20.3 | +0.8 |
| slow_tt | 2024-06-15 | 600 → 1120 | 72.80 | 22.9 | 20.2 | +0.7 |
| window_jul | 2024-07-01 | 600 → 1250 | 58.68 | 24.2 | 23.1 | +3.6 |

## Conclusion

- **22.7%** of the cumulative seasonal boll exposure arrives when the sun is below 30°.
- Only **19.5%** of the seasonal boll exposure arrives in the last 30 days, 1–30 September.
- Relative to the no-defoliation baseline, 15 August defoliation raises season boll exposure by
  **6.6%** and 1 September defoliation by **4.3%**.
- The budget contains no carbon: the leaves that were removed would have fixed carbon, and this is not
  modeled. The result must therefore not be read as "earlier defoliation is always better."
- The result is stable in direction under the tested thermal-time variants and more sensitive to the
  choice of season-window start.

## Limitations

- Organs are not followed across days; the quantities are class aggregates per unit boll area, not the
  lifetime of one boll.
- Defoliation occurs once on a specified date; gradual defoliation is not modeled.
- One site, one cultivar, and no density axis.
- The season is constructed from a third-party weather record that is not included in the repository.

## Reproduction and artifacts

The E8 batch driver is internal and is not included in this review copy. The source weather record is
not redistributed; its checksum and provenance are in
[`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md).

- [`results/e8/e8.json`](../e8/e8.json)
- [`results/e8/sens.json`](../e8/sens.json)
- [`docs/figs/fig_season_curve.pdf`](../../docs/figs/fig_season_curve.pdf) (paper Fig. 6)
