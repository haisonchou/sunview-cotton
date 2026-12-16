# Experiment report — E3: Defoliation and topping

*Paper:* §4.4, Fig. 6, Table IV.  
*Data:* [`results/e3/e3.json`](../e3/e3.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

How do defoliation and topping change the canopy total and the exposure of the bolls? The two
quantities cannot be separated in a canopy-level sensor.

## Setup

- Date: 30 July 2024, with a 15-minute sun path.
- Grid: defoliation 0%, 30% and 60% × topping at nodes 12, 15 and 18, nine canopies in total.
  Defoliation removes leaf organs oldest first.
- Beam: 288 px / 1.8 m. The 1.8 m extent covers the topping-18 projection while keeping the
  6.25 mm pixel pitch.
- Density is fixed at 18 plants/m². No density axis is estimated.

## Results

| Case | Defoliation | Topping node | LAI | Leaf exposure (h) | Boll exposure (h) | Total exposure (m²·h) |
|---|---|---|---|---|---|---|
| d0_t12 | 0.0 | 12 | 3.09 | 1.038 | 0.791 | 4.31 |
| d0_t15 | 0.0 | 15 | 3.85 | 1.026 | 0.691 | 4.84 |
| d0_t18 | 0.0 | 18 | 4.99 | 1.059 | 0.615 | 6.03 |
| d30_t12 | 0.3 | 12 | 2.18 | 1.245 | 0.813 | 4.04 |
| d30_t15 | 0.3 | 15 | 2.67 | 1.271 | 0.725 | 4.57 |
| d30_t18 | 0.3 | 18 | 3.44 | 1.245 | 0.655 | 5.46 |
| d60_t12 | 0.6 | 12 | 1.27 | 1.423 | 0.871 | 3.53 |
| d60_t15 | 0.6 | 15 | 1.53 | 1.612 | 0.789 | 4.04 |
| d60_t18 | 0.6 | 18 | 2.02 | 1.768 | 0.718 | 5.13 |

## Conclusion

- With 60% defoliation (relative to `d0_t15`), per-area leaf exposure increases by **57.1%**, boll
  exposure by **14.1%**, and the canopy total decreases by **16.6%**.
- More topping (18 nodes) increases the total but lowers boll exposure: more leaves do not necessarily
  mean more light on the bolls.
- Consequently, whether defoliation harms yield and whether it helps boll opening are separate
  questions that the twin can evaluate separately.

## Limitations

- One day and one density. The density axis is not varied: in-row spacing changes while the plant
  count is fixed, so no density conclusion is reported.
- Defoliation removes whole leaf organs, oldest first, and does not model changes in leaf water
  content or colour caused by a defoliant.
- The model does not include carbon, so the result is not an agronomic recommendation.

## Reproduction and artifacts

From the repository root:

```bash
python -m clb e3 --config configs/e3_management.yaml --out results/e3/e3.json
```

- [`results/e3/e3.json`](../e3/e3.json)
- [`docs/figs/fig_manage.pdf`](../../docs/figs/fig_manage.pdf) (paper Fig. 6)
