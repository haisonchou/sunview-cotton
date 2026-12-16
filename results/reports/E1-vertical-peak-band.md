# Experiment report — E1: The beam-visible peak band moves with solar elevation

*Paper:* §4.2, Fig. 3, Table II.  
*Data:* [`results/e1/e1.json`](../e1/e1.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

With the canopy and azimuth fixed and only solar elevation changed, does the height band with the
largest beam-visible projected-area ratio move downward as the sun lowers?

## Setup

- Date and geometry: 30 June 2024, azimuth 135°, with seven solar elevations:
  69°, 55°, 45°, 35°, 29°, 22° and 15°. The table below compares the two extremes.
- Canopy: `tt=1250 °C·d`, 18 plants/m², topping at node 15, `branch_len=0.085`, `internode_len=0.0425`,
  LAI 3.85.
- Beam: parallel projection at 256 px / 1.6 m; one pixel is 3.9 × 10⁻⁵ m².

## Results

| Case | LAI | Top @69° (%) | Bottom @69° (%) | Top/bottom @69° | Top @15° (%) | Bottom @15° (%) | Top/bottom @15° |
|---|---|---|---|---|---|---|---|
| base | 3.85 | 65.8 | 3.2 | 20.29 | 32.7 | 21.8 | 1.5 |
| defol60 | 1.53 | 65.8 | 0.0 | — | 32.7 | 34.3 | 0.95 |
| topping12 | 3.09 | 43.5 | 3.6 | 12.22 | 25.7 | 22.0 | 1.17 |

For the base canopy the highest band at 15° is 0.1–0.2 m (band fraction 36.3%). The defol60
top/bottom ratio at 69° is undefined because the bottom band has no visible leaf area.

## Conclusion

- At noon the peak is at the top of the canopy (`base`: 65.8% versus 3.2%, or 20.3×).
- At 15° the peak band moves to 0.1–0.2 m, but the top band still exceeds the bottom band (32.7%
  versus 21.8%; 1.5×). The vertical order does **not** invert.
- The finding is thus a downward shift of the peak band, not a reversal of the vertical profile. A
  single-sun proxy can differ from daily totals and from the order of daily values; E2 tests the daily
  sun path.

## Limitations

- One date (30 June) and one azimuth (135°). The lowest sampled elevation is 15°, so sunrise/sunset
  extremes and other azimuths are not covered.
- The proxy uses the direct beam only; diffuse sky is tested separately in E7, and leaf transmission is
  not modeled.
- The values are ratios of projected visible area to geometric organ area, not the fraction of leaf
  surface that is lit.

## Reproduction and artifacts

From the repository root, the public CLI can reproduce this snapshot:

```bash
python -m clb e1 --config configs/e1_snapshot.yaml --out results/e1/e1.json
```

- [`results/e1/e1.json`](../e1/e1.json)
- [`docs/figs/fig_flip_film.pdf`](../../docs/figs/fig_flip_film.pdf) (paper Fig. 3)
