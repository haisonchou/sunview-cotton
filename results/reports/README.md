# Experiment reports

Human-readable English reports for the experiments in the paper. Each report summarizes the
corresponding JSON files under `results/`; the JSON files remain authoritative. The internal batch
drivers and the internal report generator are not included. E1–E3 can be rerun with the `clb` package;
the other results are provided as artifacts (see [`docs/REPRODUCIBILITY.md`](../../docs/REPRODUCIBILITY.md)).

| Report | Experiment | One-line result |
|---|---|---|
| [`00-crown-width-calibration.md`](00-crown-width-calibration.md) | Calibration | `branch_len` 0.085 → crown half-width 0.334 m, closure 0.88; scan r95 0.321 m |
| [`E1-vertical-peak-band.md`](E1-vertical-peak-band.md) | E1 | Peak band 0.7–0.8 m → 0.1–0.2 m; top/bottom 20.3× → 1.5× |
| [`E2-season-and-low-sun.md`](E2-season-and-low-sun.md) | E2 | Leaf exposure 1.136 → 0.770 h; low-sun share 21.9% → 32.3% |
| [`E3-defoliation-and-topping.md`](E3-defoliation-and-topping.md) | E3 | 60% defoliation: canopy total −16.6%, per-leaf +57.1%, per-boll +14.1% |
| [`E4-pada-architecture-classes.md`](E4-pada-architecture-classes.md) | E4 | 8 of 9 PADA regions; within-region spread up to 0.26 h, between-region 0.20 h |
| [`E5-cycles-validation.md`](E5-cycles-validation.md) | E5 | Total-area ratio 0.9998–1.0006, WAPE ≤ 2.1%, Spearman ≥ 0.997 |
| [`E7-diffuse-sky.md`](E7-diffuse-sky.md) | E7 | Base: 23.1% of boll exposure (25.0% all organs) from diffuse; bottom band +100% |
| [`E8-season-integration.md`](E8-season-integration.md) | E8 | 22.7% of season boll exposure below 30°; 19.5% in the last 30 days; early defoliation +6.6%/+4.3% |
| [`E9-raster-speed-accuracy.md`](E9-raster-speed-accuracy.md) | E9 | WAPE 62.5% → 1.5% from 64 → 512 px; mean raster time 0.076 → 0.589 s |
| [`V2-resolution-sensitivity.md`](V2-resolution-sensitivity.md) | V2 sensitivity | 512-px reruns preserve directions; absolute E8 season total +6.3% |
| [`R1-crop3d-geometry-anchors.md`](R1-crop3d-geometry-anchors.md) | E6 (real scans) | Crown r95 0.321 vs 0.334 m; real α/β concentrated within ±20° |
| [`R2-image-scale-anchor.md`](R2-image-scale-anchor.md) | E6 (image scale) | Row spacing calibrates GSD 10.58 mm/px; visible lint blobs 0.69× the modeled open-boll diameter |

E6 is the scan-and-image geometry check; its two reports are R1 and R2. The experiment-level index on
the repository home page links the reports and their result files.

## Conventions

- Reports use the six-part structure: purpose, setup or method, results, conclusion, limitations,
  reproduction and artifacts.
- Tables are rounded from the JSON files under `results/`. The JSON files are the authoritative
  records and hold the full per-row data and settings.
- The internal working reports are not included; these review-copy reports are English translations
  with internal issue references, local paths and tool commands removed.
