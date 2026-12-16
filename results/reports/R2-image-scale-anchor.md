# Experiment report — R2 (E6): Image-scale anchor

*Paper:* §4.5.  
*Data:* [`results/scans/image_scale.json`](../scans/image_scale.json),
[`results/scans/blobs.json`](../scans/blobs.json).

> Human-readable report for the review copy. Tables are rounded from the JSON files above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

Can the 30 September UAV frame validate the geometric scale? Brightness cannot be used because
exposure, white balance and the white mulch are unknown. The check therefore uses geometric self-
calibration from the known row spacing.

## Method

1. The row spacing of 0.76 m is known. Search image tilt, remove a column-mean trend and take the
   main peak between 30 and 200 px in the Fourier transform of the row pattern.
2. Threshold white, low-saturation pixels and extract connected components of 4–400 px²; summarize
   their area distribution.
3. Compare the visible lint blobs with the modeled open-boll diameter (74 mm) at the same ground
   sampling distance (GSD).

The field image is a third-party record and is not redistributed; see
[`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md).

## Results

The row period is 71.8 px, giving a GSD of **10.58 mm/px**. The modeled open boll is 7.0 px or
38.4 px² at this scale.

| Brightness threshold | Blobs | Median area (px²) | Median diameter (mm) | Ratio, image / model |
|---|---|---|---|---|
| 0.55 | 7494 | 15.0 | 46.3 | 0.625 |
| 0.60 | 7563 | 18.0 | 50.7 | 0.685 |
| 0.65 | 7876 | 20.0 | 53.4 | 0.722 |
| 0.70 | 8138 | 20.0 | 53.4 | 0.722 |
| 0.75 | 8356 | 18.0 | 50.7 | 0.685 |

## Conclusion

- The image-visible lint blobs have median diameters of **46–53 mm**, about **0.69×** the modeled
  open-boll diameter of 74 mm at the same GSD.
- This is not simply a model that is too large. Bracts cover the lower part of the boll, so the image
  sees the exposed lint, while the model draws the outer envelope.
- The model's boll should be read as an **outer-shell size**, not as the size of the visible lint tuft.

## Limitations

- The GSD is constrained by one known scalar, row spacing; the tilt search reaches +8°, within the
  ±12° search range.
- The brightness-threshold sweep reports a range, not a confidence interval.
- Connected components can merge neighbouring bolls (truncated at 400 px²) and miss bolls hidden by
  leaves.
- One frame and one field treatment, with no cross-plot replication.

## Reproduction and artifacts

The image-scale and blob processing drivers are internal and are not included. The review copy
provides the derived measurements.

- [`results/scans/image_scale.json`](../scans/image_scale.json)
- [`results/scans/blobs.json`](../scans/blobs.json)
- [`docs/DATA_SOURCES.md`](../../docs/DATA_SOURCES.md)
