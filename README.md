# Sun-View Rendering for Estimating Organ-Level Light Exposure in a Cotton Canopy

**Anonymized code, results and supplementary package for double-blind review (ICME 2027 submission).**

Canopy-level sensors tell us how much light a field intercepts, not how much reaches each leaf or
boll. This repository contains the core Python package, configurations, result files, figures and
single-PDF supplementary document behind a method that estimates **daily direct-beam exposure for
every organ** of a rule-based cotton canopy. The idea is simple: point an orthographic, instance-ID camera along
the sun's direction, let each visible pixel count for the organ that owns it, weight projected area
by clear-sky direct normal irradiance, and integrate over the day.

![Daily direct-beam exposure of the twin: appearance versus per-organ exposure](docs/figs/fig_teaser.png)

*Fig. 1 — (a) the calibrated cotton twin as a camera sees it at 69° solar elevation; (b) the same
organs colored by estimated daily direct-beam exposure on 30 June 2024, integrated over all 15-minute
solar positions of the day (leaves shown at 35% opacity). Brighter means more direct-beam exposure.*

## Core claims and evidence

The paper's strongest results are not just that more sampling is more accurate. They are that
per-organ exposure can be measured and checked, that defoliation changes the distribution of
exposure, and that the direction budget changes which bolls are selected, with a measurable
difference between exact top-21 recovery and gain coverage. The repository is organized around
these three claims.

| Claim | Short answer | Main evidence |
|---|---|---|
| **C1 — Measurement** | Per-organ daily direct-beam exposure can be estimated at 288 px and checked against ray-traced first-hit visibility. | Fig. 3; `results/e5/e5.json`; `results/paired/paired.json`; `results/daily/daily.json` |
| **C2 — Defoliation** | Canopy interception and per-unit-area boll exposure can move in opposite directions; the gain is concentrated in a few bolls. | Table III; `results/e3/e3.json`; `results/paired/paired.json`; `results/robustness/paired_2024-09-30.json` |
| **C3 — Sampling** | Fewer solar directions can preserve most gain coverage while missing some exact top-21 bolls; the two tested dates differ. | Table III(b); Fig. S6; Tables S16–S17; `results/snapshot/*.json` |

### C1 — Per-organ direct-beam exposure is estimated and validated

Across 12 canopy–sun configurations, the ratio of ray-traced to rasterized total visible area is
0.9998–1.0006, the maximum instantaneous area-weighted difference is 2.1%, and the minimum rank
correlation is 0.997 (`results/e5/e5.json`). At the 288 px working point on 30 July, boll-level daily
WAPE is 0.56% for the intact canopy and 0.50% after 60% defoliation, with P95 relative errors 8.5%
and 6.5% (`results/paired/paired.json`, Fig. 3). The corresponding all-organ WAPE is 0.68–0.71%;
the 1024→2048 reference convergence for boll exposure is about 0.07% WAPE. These are spatial-reference
checks at the 15-minute path, not a per-boll temporal-step convergence test.

### C2 — Defoliation can lower the canopy total while raising per-area exposure

Removing 60% of leaf organs (oldest first) on 30 July 2024 reduces total canopy interception by
16.6% (4.84→4.04 m²·h) while raising exposure per unit leaf area by 57.1% and per unit boll area by
14.1% (0.691→0.789 h). The intact and defoliated canopies contain the same 210 bolls and the same
total boll surface area. The gain is concentrated: the median paired absolute gain is 0.0153 h in
area-normalized boll exposure (P25 0.0000, P75 0.1352 h), 108/210 bolls have a paired gain above the
absolute daily-dose tolerance at both the 1024 and 2048 px references, and the top 21 bolls carry
42.2% of the positive gain (`results/paired/paired.json`, Table III). On 30 September, 110/210 bolls
are resolved positive and the top 21 carry 61.4% (`results/robustness/paired_2024-09-30.json`).

### C3 — Direction sampling changes the top-21 selection

Use the 15-minute full-day result as the reference trajectory; the 1024 and 2048 px images are
spatial references on that path. The selection task is fixed: choose the 21 bolls with the largest
per-boll added interception ΔD (m²·h), ranked against the same-day full-day 1024 px reference; ties
are broken by boll index. Coverage is the selected share of the reference's total positive gain.

| 288 px candidate | 30 July: hits / 21 (coverage) | 30 September: hits / 21 (coverage) |
|---|---:|---:|
| Noon snapshot | 8/21 (31.9%) | 20/21 (59.1%) |
| Fixed three-frame | 10/21 (33.1%) | 21/21 (61.4%) |
| Five directions | 18/21 (41.0%) | 20/21 (61.2%) |
| Full day | 21/21 (42.2%) | 21/21 (61.4%) |

The table separates two questions. On 30 July, five directions cover 41.0% of positive gain—close to
the full-day 42.2%—but still miss three of the exact top 21. On 30 September, three directions
already match the full day on both metrics, while five directions miss one because the fixed index
set changes. The fixed-scheme curve is not monotone (N=21 on 30 July gives 20/21); it is not a
universal sampling minimum. The 1024/2048 references give the same hits and coverage within 0.02
percentage points; this is a spatial-resolution check, not per-boll temporal convergence.

### One missed boll shows where the noon snapshot loses

Boll 187 (plant 12, height 0.51 m) is in the full-day top 21 but not the noon top 21; 69.2% of its
weighted daily gain arrives in the first third of the sampled daylight interval and only 0.15% at
solar noon. Ten of the 13 top-21 bolls missed by the noon snapshot on 30 July peak between 9:00 and
11:30 local clock time (UTC+8) (`results/snapshot/example_boll.json`, Fig. S7). This is a fixed-rule
mechanistic example, not a population estimate.

### What the core claims do not establish

- Evidence is from two simulated dates, one rule-based 14-plant canopy geometry and clear-sky direct
  beam; there are no field measurements of light, yield or defoliation timing.
- The 5/15/30-minute check is a daily-total check; it does not establish per-boll temporal-step
  convergence.
- The fixed-scheme direction results are not a universal direction budget; exact top-21 membership
  and gain coverage are different questions.
- The 30 September similarity is not statistical equivalence.

### Other results in the package

- **Vertical redistribution (E1).** The beam-visible projected-area ratio is highest in the
  0.7–0.8 m band at 69° solar elevation and in the 0.1–0.2 m band at 15°; the top/bottom band ratio
  falls from 20.3× to 1.5× (`results/e1/e1.json`, Sec. 4.2).
- **Low-sun share (E2).** Between 30 June and 30 September, the share of daily leaf exposure
  arriving below 30° rises from 21.9% to 32.3%; per-area leaf exposure falls from 1.136 to 0.770 h
  and the top/bottom decile ratio falls from 6.1× to 1.8× (`results/e2/e2.json`, Sec. 4.3).
- **Architecture class (E4).** The 27 modeled canopies occupy 8 of 9 PADA regions; within-region
  spread can exceed the between-region spread (`results/e4/e4.json`, Sec. 4.6).
- **Season integration (E8).** Of cumulative modeled boll exposure, 20% arrives in 1–30 September
  and 23% arrives below 30°; removing 60% of leaves on 15 August or 1 September raises the season
  boll total by 6.6% and 4.3% (`results/e8/e8.json`, Sec. 4.3).

## Checks that bound the core claims

A 512-pixel rerun left the share-based conclusions and the direction of the defoliation effect
unchanged while absolute season totals increased (`results/v2/`). A sampled diffuse sky (assumed
diffuse fraction 20% of global horizontal irradiance) contributes 25% of modeled exposure summed over
all organs (23% for bolls) and changes the top/bottom exposure ratio from 8.7× to 5.4×
(`results/e7/e7.json`); rasterization accuracy improves from WAPE 62.5% at 64 px to 1.5% at 512 px
(`results/e9/e9.json`). A batch comparison that separates Blender startup/scene loading from
per-direction rendering found no stable raster speed advantage; the daily benchmark points and
repeat ranges are in `results/daily/daily.json`.

## Visual highlights

![One canopy, three readings: render, exposure and translucent-leaf view](docs/figs/fig_hero.png)

*One canopy, three readings: (a) the camera-like Cycles render; (b) estimated daily direct-beam
exposure on the same organs; (c) the same exposure colours with leaves at 35% opacity, revealing the
bolls inside the canopy. This is an additional rendering of the twin, not a numbered paper figure.*

![Beam-visible projected area at four solar elevations](docs/figs/fig_flip_film.png)

*Fig. 4 — Sun-angle sweep. Beam-visible projected area per unit organ area at 69°, 45°, 29° and 15°
solar elevation (single-sun values, not daily exposure; bolls are hidden in the display only). The
brightest band moves from 0.7–0.8 m to 0.1–0.2 m; the top band falls from 65.8% to 32.7% while the
bottom band rises from 3.2% to 21.8%.*

| | |
|:--:|:--:|
| ![Real cotton scan next to the calibrated twin](docs/figs/fig_real_twin.png) | ![Daily boll exposure through the season](docs/figs/fig_season_curve.png) |
| **Supplementary Fig. S4 — Real scan vs twin.** (a) one of the Crops3D cotton scans; (b) the calibrated twin with the same camera, sun, sky and scale (bar: 0.5 m). | **Fig. 6 — Season at 3-day sampled dates.** Daily boll exposure as the canopy grows in thermal time. Removing 60% of leaves on 15 August or 1 September is associated with higher exposure, and the difference narrows. |
| ![Defoliation and topping scenarios](docs/figs/fig_manage.png) | ![PADA architecture classes against boll exposure](docs/figs/fig_pada.png) |
| **Additional visual — Management grid** (not a main-paper figure). Nine defoliation × topping cases plotted as exposure per unit leaf area against exposure per unit boll area. | **Supplementary Fig. S5 — Architecture vs light.** 27 canopies in the PADA plane, with the real Crops3D scans in gray; right: regional means and within-region ranges. The within-region spread can exceed the between-region spread. |
| ![Direction-sampling budget](docs/figs/fig_sampling_budget.png) | ![Missed-boll example](docs/figs/fig_example_boll.png) |
| **Supplementary Fig. S6 — Direction-sampling budget.** Hits (a) and coverage (b) against the full-day 1024-px reference for fixed-scheme candidates; 2048 px agrees, and the curve is non-monotone. | **Supplementary Fig. S7 — Missed-boll example.** Boll 187: 69.2% of weighted gain in the first third of the sampled daylight interval, 0.15% at noon; 10/13 missed top-21 bolls peak 9:00–11:30 (UTC+8). |

All main-paper figures (Figs. 1–6, including the pipeline and seasonal summary) and the supplementary
figures are in [`docs/figs/`](docs/figs/).

## Where to look first

| Question | Open |
|---|---|
| What are the core claims and how are they supported? | The **Core claims and evidence** section above |
| What is the method, in one picture? | [`docs/figs/fig_pipeline.png`](docs/figs/fig_pipeline.png) (Fig. 2) |
| What does fewer directions lose? | The **C3** table above; [`docs/figs/fig_sampling_budget.png`](docs/figs/fig_sampling_budget.png); Table S17 |
| What does a missed boll look like? | The missed-boll example above; [`docs/figs/fig_example_boll.png`](docs/figs/fig_example_boll.png); Fig. S7 |
| Which paper item comes from which file? | [`docs/RESULTS_GUIDE.md`](docs/RESULTS_GUIDE.md) |
| What can I rerun in this copy? | [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md) |
| Where does third-party data come from? | [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) |
| Where is the report for each experiment? | [`results/reports/README.md`](results/reports/README.md) (also the Experiment index below) |
| The paper's single supplementary PDF | [`supplement/ICME2027_supplement.pdf`](supplement/ICME2027_supplement.pdf) |

## Experiment index

Each experiment has a report in [`results/reports/`](results/reports/) and
machine-readable result files under [`results/`](results/). The reports summarize the JSON files; the
JSON files remain authoritative. E1–E3 can be rerun with the included `clb` package; E5, E9, the
daily benchmark, paired analysis and viewport audit can be rerun with the public drivers under
`tools/` (Blender 5.3 is needed for the ray-traced reference). E4, the calibration and the scan
statistics are provided as artifacts (see [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md)).

| ID | What it tests | Headline result | Report | Result data |
|---|---|---|---|---|
| Calibration | Crown width against field row closure | `branch_len` 0.085 → half-width 0.334 m, closure 0.88; scan r95 0.321 m | [report](results/reports/00-crown-width-calibration.md) | [`width.json`](results/calib/width.json) |
| E1 | Vertical peak band versus solar elevation | Peak band moves from 0.7–0.8 to 0.1–0.2 m; top/bottom 20.3× → 1.5× | [report](results/reports/E1-vertical-peak-band.md) | [`e1.json`](results/e1/e1.json) |
| E2 | Seasonal change and low-sun share | Leaf exposure 1.136 → 0.770 h; low-sun share 21.9% → 32.3% | [report](results/reports/E2-season-and-low-sun.md) | [`e2.json`](results/e2/e2.json) |
| E3 | Defoliation and topping | 60% defoliation: canopy total −16.6%, per-leaf +57.1%, per-boll +14.1%; median paired absolute gain 0.0153 h | [report](results/reports/E3-defoliation-and-topping.md) | [`e3.json`](results/e3/e3.json) |
| E4 | Do PADA architecture classes constrain light? | 8 of 9 regions; within-region spread up to 0.26 h versus between-region 0.20 h | [report](results/reports/E4-pada-architecture-classes.md) | [`e4.json`](results/e4/e4.json), [`spread.json`](results/e4/spread.json) |
| E5 | Rasterizer versus ray-traced visibility | Total-area ratio 0.9998–1.0006; WAPE ≤ 2.1%; Spearman ≥ 0.997 | [report](results/reports/E5-cycles-validation.md) | [`e5.json`](results/e5/e5.json) |
| E6 | Real scans and image-scale anchors | Crown r95 0.321 versus 0.334 m; visible lint 0.69× the modeled open boll | [R1](results/reports/R1-crop3d-geometry-anchors.md), [R2](results/reports/R2-image-scale-anchor.md) | [`profiles.json`](results/scans/profiles.json), [`pada.json`](results/scans/pada.json), [`image_scale.json`](results/scans/image_scale.json), [`blobs.json`](results/scans/blobs.json) |
| E7 | Diffuse-sky contribution | Base: 23.1% of boll exposure from diffuse (25.0% all organs); bottom band +100% | [report](results/reports/E7-diffuse-sky.md) | [`e7.json`](results/e7/e7.json) |
| E8 | Season at 3-day sampled dates and early defoliation | 22.7% of season boll exposure below 30°; 19.5% in the last 30 days; early defoliation +6.6%/+4.3% | [report](results/reports/E8-season-integration.md) | [`e8.json`](results/e8/e8.json), [`sens.json`](results/e8/sens.json) |
| E9 | Raster speed–accuracy | WAPE 62.5% → 1.5% from 64 → 512 px; mean raster time 0.076 → 0.589 s | [report](results/reports/E9-raster-speed-accuracy.md) | [`e9.json`](results/e9/e9.json) |
| Daily | Full-day raster versus Cycles reference | All-organ WAPE 0.68–0.71% at 288 px; boll WAPE 0.56%/0.50%; no stable batch speed advantage | [report](results/reports/DAILY-daily-integral-benchmark.md) | [`daily.json`](results/daily/daily.json) |
| Paired | Per-boll defoliation gain | 210 identical bolls; median area-normalized gain 0.0153 h; 108/210 resolved positive at both references; top decile 42.2% of gain | [report](results/reports/PAIRED-paired-defoliation.md) | [`paired.json`](results/paired/paired.json) |
| Robustness | 30 September paired robustness | 110/210 resolved positive; top decile 61.4% of gain | [report](results/reports/ROBUSTNESS-0930-paired.md) | [`paired_2024-09-30.json`](results/robustness/paired_2024-09-30.json) |
| Snapshot | Noon snapshot versus full-day selection | 30 July: full 21/21 vs noon 8/21; 30 September: full 21/21 vs noon 20/21, three-frame 21/21 (288 px); 1024/2048 agree | [report](results/reports/SNAPSHOT-snapshot-vs-full-day.md) | [`snapshot.json`](results/snapshot/snapshot.json), [`snapshot_table.csv`](results/snapshot/snapshot_table.csv) |
| Sampling | Direction-sampling budget | 30 July: N=3 10/21, N=5 18/21 (41.0%), N=15 21/21; 30 September: N=3 21/21, N=5 20/21 | [report](results/reports/SAMPLING-direction-sampling-budget.md) | [`sampling_budget.json`](results/snapshot/sampling_budget.json) |
| Missed boll | Single-boll miss mechanism | Boll 187: 69.2% of weighted gain in first third; 0.15% at noon; 10/13 missed peak 9–11.5 h | [report](results/reports/EXAMPLE-missed-boll.md) | [`example_boll.json`](results/snapshot/example_boll.json) |
| Viewport | Full-day projection framing | No clipping; minimum margin 0.061 m | [report](results/reports/VIEWPORT-viewport-margin.md) | [`viewport.json`](results/viewport/viewport.json) |
| Sens | Time-step and 30 September stress | Daily WAPE 0.40–1.02% across steps/dates | [report](results/reports/DAILY-SENS-time-step-low-sun.md) | [`sensitivity.json`](results/daily_sens/sensitivity.json) |
| V2 | 512-px sensitivity check | Directions preserved; absolute E8 season total +6.3% | [report](results/reports/V2-resolution-sensitivity.md) | [`sensitivity.json`](results/v2/sensitivity.json) |

E6 is the scan-and-image geometry check; its two reports are R1 and R2.

## Repository map

```
.
├── clb/                      core Python package: geometry, rasterizer, solar path, budget, weather
├── configs/                  YAML inputs for E1–E5, the daily benchmark and the sensitivity sweep
├── tools/                    public drivers: E5/E9, daily benchmark, paired/snapshot/sampling analysis, viewport, figures
├── groimp/                   GroIMP RGG growth rules (Model.rgg, parameters.rgg)
├── blender/                  Blender 5.3 scenes: ID renders, dose renders, real-vs-twin
├── tests/                    pytest suite
├── results/                  JSON results: E1–E9, daily, paired, snapshot, viewport, daily_sens, calibration, scans
│   └── reports/              English experiment reports and index
├── docs/
│   ├── figs/                 paper figures (PDF + PNG)
│   ├── RESULTS_GUIDE.md      paper item → result file → fields
│   ├── REPRODUCIBILITY.md    environment and what is runnable here
│   └── DATA_SOURCES.md       third-party data sources, provenance and licenses
├── media/supplementary.mp4   48 s day-arc video (auxiliary)
├── supplement/               the single supplementary PDF
├── README.md
├── LICENSE                   MIT (code and derived results; no third-party raw data included)
└── pyproject.toml
```

This review copy includes the core Python package, the result/figure artifacts, the English
experiment reports in [`results/reports/`](results/reports/), and the minimal public drivers under
`tools/`. The remaining internal workflow scripts are not included; E4, the calibration and the scan
statistics are provided as result artifacts.

## Quick start

```bash
python -m pip install -e ".[dev]"
python -m clb selftest       # ~5 s
python -m pytest -q
```

The included package can rerun the three snapshot experiments without Blender:

```bash
python -m clb e1 --config configs/e1_snapshot.yaml  --out results/e1/e1.json
python -m clb e2 --config configs/e2_season.yaml    --out results/e2/e2.json
python -m clb e3 --config configs/e3_management.yaml --out results/e3/e3.json
```

With Blender 5.3 available (`blender` on PATH, or set `BLENDER=/path/to/blender`), the public
drivers can rerun the ray-traced checks and the 30 July daily benchmark:

```bash
python tools/run_e5_validate.py
python tools/run_e9_speed.py
python tools/run_daily_benchmark.py
python tools/analyze_paired.py
python tools/make_paired_table.py
python tools/run_daily_benchmark.py --config configs/daily_robustness_0930.yaml \
  --out results/robustness/daily_2024-09-30.json --raster-repeat 1 --reference-repeat 1
python tools/analyze_paired.py --daily results/robustness/daily_2024-09-30.json \
  --out results/robustness/paired_2024-09-30.json --experiment paired_0930
python tools/analyze_snapshot.py   # needs the ID renders under out/daily/<date>/
python tools/make_snapshot_table.py
python tools/analyze_sampling_budget.py
python tools/analyze_example_boll.py   # needs the 30 July 1024-px ID renders
python tools/check_viewport.py
python tools/make_figs.py
```

The remaining experiment drivers (E4, calibration and scan extraction) are internal and are not part
of this review copy; their outputs are provided under `results/` and `docs/figs/`.
[`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md) states exactly what can be rerun here. Commands
write to the canonical `results/` paths; copy the files first if you want to compare runs.

## Paper item → artifact (summary)

| Paper item | Result / evidence file | Figure |
|---|---|---|
| Fig. 1 (appearance vs exposure), §3.3 | rendered from the twin | `docs/figs/fig_teaser.png` |
| Fig. 2 (pipeline) | schematic | `docs/figs/fig_pipeline.png` |
| Table S1 (experiment overview) | settings in `configs/` | — |
| Fig. 3, §4.1 (boll WAPE/P95 and all-organ benchmark) | `results/paired/paired.json` (boll WAPE/P95), `results/daily/daily.json` (all-organ sweep and timing) | `docs/figs/fig_daily.pdf` |
| Fig. 4, Table I, §4.2 (E1) | `results/e1/e1.json` | `docs/figs/fig_flip_film.pdf` |
| Fig. 5, Table II, §4.3 (E2) | `results/e2/e2.json` | `docs/figs/fig_season.pdf` |
| Fig. 6, §4.3 (E8, season at 3-day sampled dates) | `results/e8/e8.json`, `results/e8/sens.json` | `docs/figs/fig_season_curve.pdf` |
| Table III, §4.4 (E3 paired defoliation and top-21 selection) | `results/e3/e3.json`, `results/paired/paired.json`, `results/snapshot/snapshot.json` | — |
| Table S16, Fig. S6, Table S17, §4.4 (288-px comparison and sampling budget) | `results/snapshot/snapshot.json`, `results/snapshot/snapshot_table.csv`, `results/snapshot/sampling_budget.json` | `docs/figs/fig_sampling_budget.pdf` |
| Fig. S7, §4.4 (single-boll missed example) | `results/snapshot/example_boll.json` | `docs/figs/fig_example_boll.pdf` |
| Supplementary Fig. S4, §4.5 (real scan vs twin) | `results/scans/*.json`, `results/calib/width.json` | `docs/figs/fig_real_twin.pdf` |
| Supplementary Fig. S5, §4.6 (PADA classes, E4) | `results/e4/e4.json`, `results/e4/spread.json` | `docs/figs/fig_pada.pdf` |
| §4.1 (E5, ray-traced reference) | `results/e5/e5.json` | — |
| §5 (E7, diffuse sky) | `results/e7/e7.json` | — |
| §4.1 (E9, resolution and runtime) | `results/e9/e9.json` | — |

`docs/RESULTS_GUIDE.md` gives the exact field names, definitions and which experiments can be rerun
with the included `clb` package. All figures are provided as generated artifacts. Each result JSON
records its config path and hash, package version and environment; the short `git` field is a
provenance label from the development repository, whose history was reset for this anonymized copy.

## Scope and limitations

The paper reports **modeled clear-sky direct-beam exposure**, not field measurements of light, yield or
defoliation timing. The main experiments omit diffuse sky, reflection, leaf transmission and leaf
thickness (E7 tests a sampled diffuse sky as a sensitivity check). The twin uses one cultivar, one
site and one year; the 14-plant scene (2 rows × 7 plants) has no neighboring rows or periodic
boundary. Season totals are sensitive to raster resolution (see `results/v2/`). The defoliation
results are comparisons of modeled exposure between scenarios, not agronomic recommendations. The
direction-sampling results use two tested dates and fixed-scheme direction sets; the 1024/2048
reference check tests spatial resolution, not per-boll temporal-step convergence. The comparison with
Crops3D scans is post-hoc and at a different phenological stage. Full discussion is in Sec. 5 of the
paper.

## Data, code and licenses

- **Core code, our derived results/figures and the English experiment reports:** MIT License (see `LICENSE`).
- **Third-party datasets are not redistributed.** No weather record, Crops3D point cloud or field
  image is stored in this repository; only our derived results are included. Sources, checksums and
  licenses are in [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md).
- **Crops3D scans (Zhu et al., 2024, CC BY 4.0):** the 9.4 GB point clouds are not included; derived
  summary statistics are in `results/scans/`, `results/e4/` and `results/calib/`.
- **2024 weather record (He et al., 2026, Scientific Data, doi:10.1038/s41597-026-08656-4):** not
  included; source, checksum and license notes are in `docs/DATA_SOURCES.md`.
- The figures are provided as rendered artifacts and can be rebuilt with `tools/make_figs.py`. The
  day-arc video is provided as a rendered artifact; its internal driver is not included.

## Supplementary document

The supplementary material is a **single PDF** (no code archive): measurement definitions and protocol,
experimental settings, supplementary tables S1–S17 and figures S1–S7, the extended accuracy and
sensitivity analyses, and data provenance. The sampling-budget results are in Tables S16–S17 and
Figs. S6–S7. The core library, result files, figures, English experiment reports and the
minimal public drivers under `tools/` are in this repository; the remaining internal workflow drivers
are not.

## Anonymity

This is an anonymized review copy. Author names, affiliations, acknowledgments and personal links are
omitted; the repository history was reset and identity-bearing metadata was removed from the included
files. Citation information will be added after acceptance.

## Quick review path

1. The **Core claims and evidence** section above, especially the C3 sampling table.
2. Fig. 1 (top of this page) and Fig. 2 for what is measured and how; Fig. 3, Table III,
   Fig. S6, Table S17 and Fig. S7 for the evidence.
3. Table I in the paper with `results/e1/e1.json`, and the E5 summary in `results/e5/e5.json`.
4. `pip install -e ".[dev]"`, then `python -m clb selftest` and `python -m pytest -q`.
5. `docs/RESULTS_GUIDE.md` to jump from any paper figure or table to its source result file and
   fields.
6. `results/reports/README.md` for a one-page-per-experiment summary, or the
   Experiment index above.
