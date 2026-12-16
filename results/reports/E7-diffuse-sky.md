# Experiment report — E7: Diffuse-sky contribution

*Paper:* §5.  
*Data:* [`results/e7/e7.json`](../e7/e7.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

What does a direct-beam-only budget omit? How much exposure arrives from the sky, and where does it
land in the canopy?

## Setup

- Date: 30 June 2024, with a one-hour sun step.
- Sky: the upper hemisphere is sampled by 6 × 12 equal-solid-angle directions with isotropic
  radiance; the clear-sky diffuse fraction is `k_d = 0.2` (horizontal diffuse
  `D_h = 0.25 B_h`, i.e. 20% of global horizontal irradiance).
- Canopies: base, `defol60` and `topping12`; beam 256 px / 1.6 m.

## Results

Boll exposures are per-unit-area values (h). The two diffuse shares are different quantities: the
first is the share of **boll** exposure from the sky; the second is the same share summed over **all
organs**. Bottom-band uplift is the relative increase in the lowest band's leaf exposure when the sky
is included.

| Case | Beam boll (h) | Diffuse boll (h) | Total boll (h) | Boll diffuse share (%) | All-organ diffuse share (%) | Bottom-band uplift (%) | Beam top/bottom | Total top/bottom |
|---|---|---|---|---|---|---|---|---|
| base | 0.724 | 0.217 | 0.941 | 23.1 | 25.0 | 100.0 | 8.67 | 5.43 |
| defol60 | 0.838 | 0.272 | 1.110 | 24.5 | 24.3 | 91.2 | 10.35 | 6.78 |
| topping12 | 0.867 | 0.253 | 1.119 | 22.6 | 24.7 | 99.8 | 5.20 | 3.38 |

## Conclusion

- Diffuse sky accounts for **22.6–24.5%** of modeled boll exposure across the three canopies; the
  all-organ diffuse shares range from 24.3% to 25.0%. In the base canopy the diffuse share is
  **23.1% for bolls and 25.0% when all organs are included**.
- The lowest band is raised by **91–100%**. The sky compresses the top/bottom gradient from 8.67× to
  5.43× in the base canopy.
- The vertical order is unchanged: the top remains brighter than the bottom. The relative signs in the
  paper are stable, but absolute magnitudes and gradient strengths must be read with the
  direct-beam-only assumption.

## Limitations

- `k_d` is fixed at 0.2; overcast conditions (e.g. `k_d ≥ 0.6`) are not tested.
- The sky is isotropic; no Perez or other non-isotropic sky model is used.
- Leaf transmission is not modeled.
- Only the base, `defol60` and `topping12` canopies on 30 June are tested; the diffuse result is not
  recomputed for the season or architecture scenarios.

## Reproduction and artifacts

The E7 batch driver is internal and is not included in this review copy. The sky profiles are shown
in the supplementary PDF, Fig. S3.

- [`results/e7/e7.json`](../e7/e7.json)
- [`supplement/ICME2027_supplement.pdf`](../../supplement/ICME2027_supplement.pdf) (Fig. S3)
