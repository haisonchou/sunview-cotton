# Experiment report — E9: Raster speed–accuracy

*Paper:* §4.1.  
*Supplement:* Table S3.  
*Data:* [`results/e9/e9.json`](../e9/e9.json).

> Human-readable report for the review copy. Tables are rounded from the JSON file above; the JSON is
> authoritative. The internal batch drivers are not included; see
> [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md).

## Purpose

For a fixed canopy and sun direction, how do raster resolution and runtime affect total visible-area
accuracy and the error of small organs? The reference is a 1024-px, 1-spp, no-bounce Cycles organ-ID
visibility image.

## Setup

- Canopy: base (`tt=1250`, LAI 3.85), 30 June 2024, azimuth 135°, solar elevations 69°, 29° and 15°.
- Raster resolutions: 64, 96, 128, 192, 256, 384 and 512 px; parallel projection over 1.6 m.
- Timing: median of three repetitions. The raster loop excludes `build_sample` (0.0959 s) and scene
  export (0.1403 s). The Cycles timing includes Blender startup and scene loading.
- Hardware for the timings: 16 logical cores, NVIDIA GeForce RTX 4060 Ti, Blender 5.3.1.

### E5/E9 setup comparison

| Setting | E5 | E9 |
|---|---|---|
| Canopies × suns | 3 × 4 (12 pairs) | 1 × 3 |
| Raster / reference | 512 px / 512 px | 64–512 px / 1024 px |
| Min-area rule | `max(ours, ref) ≥ 4 px` at this resolution | `max(raster, ref) ≥ 4` raster pixels |
| Relative error | `abs(ref − ours) / max(ref, ours, 1e-12)` | same |
| WAPE | `sum(abs(ref − ours)) / sum(ref)` | same |
| Timing boundary | render not timed | raster excludes build/export; Cycles includes startup/load |

## Results

| Resolution (px) | Mean raster time (s) | WAPE max (%) | Median relative error max (%) | Small organs (count range) | Zero-pixel organs (max) |
|---|---|---|---|---|---|
| 64 | 0.076 | 62.5 | 33.8 | 150–239 | 386 |
| 96 | 0.199 | 27.9 | 12.6 | 114–134 | 333 |
| 128 | 0.286 | 16.3 | 8.3 | 172–201 | 253 |
| 192 | 0.413 | 6.5 | 5.1 | 149–188 | 119 |
| 256 | 0.498 | 5.4 | 4.9 | 172–196 | 63 |
| 384 | 0.566 | 2.7 | 3.4 | 95–105 | 37 |
| 512 | 0.589 | 1.5 | 1.9 | 65–94 | 22 |

"Small organs" are organs below 4 px at the given resolution. The count ranges are across the three
solar elevations.

## Conclusion

- At low resolution the total-area ratio departs from 1 and WAPE is high; both errors decrease with
  resolution.
- Small organs (which fall below 4 px) are the main source of error, and their count changes with
  resolution.
- The 1024-px Cycles reference averages **2.42 s** per image, including Blender startup and scene
  loading. The mean raster time ranges from **0.076 s** at 64 px to **0.589 s** at 512 px.
- The two timing boundaries differ, so the runtimes cannot be converted directly into a like-for-like
  speed-up ratio.

## Limitations

- The reference is a fixed high-resolution ID render, not a continuous ground truth.
- Only the base canopy and three solar elevations are tested, not all 12 (canopy, sun) pairs.
- Timing includes interpreter/Blender startup overhead and was measured on one machine; the
  resolution–error curve should not be extrapolated to other scenes.

## Reproduction and artifacts

The E9 batch driver is internal and is not included. The Blender scripts that define the reference
rendering are in [`blender/`](../../blender/README.md).

- [`results/e9/e9.json`](../e9/e9.json)
- [`docs/RESULTS_GUIDE.md`](../../docs/RESULTS_GUIDE.md)
- [`supplement/ICME2027_supplement.pdf`](../../supplement/ICME2027_supplement.pdf) (E9 setup and
  timing details, Table S3)
