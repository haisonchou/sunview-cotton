# Experiment report — E5: Cycles reference validation

*Paper:* §4.1.  
*Data:* [`results/e5/e5.json`](../e5/e5.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

How far does the rasterizer's per-organ visible projected area differ from an independent ray-traced
first-hit reference?

## Method

- [`blender/render_id.py`](../../blender/render_id.py) renders an orthographic object-ID image along
  the sun direction, encoding each organ index in RGB (`i = 256R + G`).
- ID images must disable PNG dithering and use Raw colour management; otherwise the 8-bit code is
  perturbed.
- [`clb/validate.py`](../../clb/validate.py) decodes the image and compares organ areas with the
  rasterized beam area from [`clb/budget.py`](../../clb/budget.py).
- Metrics: `total_ratio = Σref / Σraster`; organ relative error
  `|ref − raster| / max(ref, raster)`; `WAPE = Σ|ref − raster| / Σref`; median and 95th percentile
  of relative error; Spearman rank correlation.
- The statistics use organs with `max(raster, ref) ≥ 4 px`. WAPE includes all organs. A zero area on
  either side contributes a 100% relative error. The result rows list `n_zero_ref`, `n_zero_ours` and
  `n_below_min_area`.

## Results

| Case | Sun (°) | Total ratio | Median relative error (%) | P95 relative error (%) | Spearman | WAPE (%) |
|---|---|---|---|---|---|---|
| base | 69 | 1.000 | 0.0 | 0.5 | 1.000 | 0.1 |
| base | 45 | 1.000 | 0.0 | 6.9 | 1.000 | 0.5 |
| base | 29 | 1.000 | 2.7 | 25.0 | 0.998 | 2.1 |
| base | 15 | 1.000 | 2.0 | 25.0 | 0.998 | 1.8 |
| defol60 | 69 | 1.000 | 0.0 | 0.4 | 1.000 | 0.1 |
| defol60 | 45 | 1.000 | 0.0 | 5.7 | 1.000 | 0.5 |
| defol60 | 29 | 1.000 | 2.7 | 20.0 | 0.997 | 2.0 |
| defol60 | 15 | 1.000 | 2.1 | 20.0 | 0.997 | 1.6 |
| topping12 | 69 | 1.000 | 1.1 | 16.2 | 1.000 | 1.1 |
| topping12 | 45 | 1.000 | 1.3 | 18.2 | 0.999 | 1.3 |
| topping12 | 29 | 1.000 | 0.4 | 11.1 | 1.000 | 0.8 |
| topping12 | 15 | 1.001 | 2.0 | 20.0 | 0.998 | 1.7 |

## Conclusion

- Across the 12 (canopy, sun) pairs the total-area ratio is **0.9998–1.0006**, WAPE is at most
  **2.1%**, and Spearman's ρ is at least **0.997**.
- The median relative error is at most **2.7%**; the 95th percentile reaches 25.0%, with the largest
  errors at organs covering only 1–2 px.
- The 0.1% value is the area-weighted error for base/solar-69°, not an overall bound across all 12
  pairs.
- The geometric visibility layer is therefore trustworthy. Uncertainty in absolute exposure comes
  from the physical assumptions (direct beam only; opaque leaves), not from rasterization.

## Limitations

- The comparison validates geometric visibility only, not the irradiance weighting.
- The ray-traced reference uses one sample per pixel and no secondary bounces; it measures pure
  first-hit visibility, not full light transport.
- E7 tests diffuse sky separately. Leaf transmission is not modeled in either experiment.

## Reproduction and artifacts

The Blender ID-render script is included in this review copy; the batch validation driver is
internal and is not included.

- [`results/e5/e5.json`](../e5/e5.json)
- [`blender/README.md`](../../blender/README.md)
