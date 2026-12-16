# Experiment report — E2: Season and low-sun share

*Paper:* §4.3, Fig. 4, Table III.  
*Data:* [`results/e2/e2.json`](../e2/e2.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

Replace one day with a season: for the same three canopies, how do daily exposure and the low-sun
share change under the real sun paths of three dates?

## Setup

- Dates: 30 June, 30 July and 30 September 2024 (maximum solar elevations 68.9°, 64.2° and 42.9°).
- Sun path: 15-minute steps, elevations above 3°, with clear-sky direct irradiance normalized by
  Meinel (extraterrestrial = 1, zenith = 0.70).
- Canopy and beam settings are the same as in E1: base, 60% defoliated (`defol60`) and topping at
  node 12 (`topping12`); 256 px / 1.6 m.

## Results

| Case | Date | Max elevation (°) | Daylight (h) | Leaf exposure (h) | Boll exposure (h) | Low-sun share (%) | Top/bottom |
|---|---|---|---|---|---|---|---|
| base | 2024-06-30 | 69.0 | 14.8 | 1.136 | 0.722 | 21.9 | 6.1 |
| base | 2024-07-30 | 64.2 | 13.8 | 1.026 | 0.691 | 20.8 | 6.3 |
| base | 2024-09-30 | 42.9 | 11.2 | 0.770 | 0.429 | 32.3 | 1.8 |
| defol60 | 2024-06-30 | 69.0 | 14.8 | 1.817 | 0.835 | 19.2 | 4.9 |
| defol60 | 2024-07-30 | 64.2 | 13.8 | 1.612 | 0.789 | 18.6 | 5.5 |
| defol60 | 2024-09-30 | 42.9 | 11.2 | 0.869 | 0.546 | 30.0 | 4.8 |
| topping12 | 2024-06-30 | 69.0 | 14.8 | 1.112 | 0.865 | 20.2 | 4.5 |
| topping12 | 2024-07-30 | 64.2 | 13.8 | 1.038 | 0.791 | 18.6 | 4.8 |
| topping12 | 2024-09-30 | 42.9 | 11.2 | 0.823 | 0.523 | 31.4 | 1.4 |

## Conclusion

- For the base canopy, per-area leaf exposure falls from 1.136 to 0.770 h (−32%) and boll exposure
  from 0.722 to 0.429 h (−41%) between 30 June and 30 September.
- The share of leaf exposure arriving below 30° solar elevation rises from 21.9% to 32.3%, while the
  top/bottom decile ratio falls from 6.1× to 1.8×. September is flatter and dimmer.
- Removing 60% of leaf organs nearly doubles per-leaf exposure (1.136 → 1.817 h in June), indicating
  strong self-shading in the intact July canopy.

## Limitations

- All three dates are clear-sky days; overcast or diffuse conditions would raise exposure in the
  lower canopy.
- The canopy is fixed at `tt=1250 °C·d`; E2 changes the sun path, not the plant.
- One cultivar and one site.

## Reproduction and artifacts

From the repository root:

```bash
python -m clb e2 --config configs/e2_season.yaml --out results/e2/e2.json
```

- [`results/e2/e2.json`](../e2/e2.json)
- [`docs/figs/fig_season.pdf`](../../docs/figs/fig_season.pdf) (paper Fig. 4)
