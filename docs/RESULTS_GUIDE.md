# Results guide: from a paper item to its artifact

Every number in the paper maps to a JSON file under `results/`. The included `clb` package can rerun
E1–E3, and the public drivers under `tools/` can rerun E5, E9, the daily benchmark, paired analysis,
the 30 September robustness run and the viewport audit (see `REPRODUCIBILITY.md`). The remaining internal workflow scripts are not
part of this review copy; the result files and figures are the distributed artifacts. Result files
record the config path and hash, package version, Python/NumPy versions and a short `git` label from
the development repository (the review copy has a fresh history, so those labels need not be commits
here).

English experiment reports for the experiments are in `results/reports/`; they summarize the JSON
files, which remain authoritative and hold the per-row data.

## Paper item → file

| Paper item | What it reports | Result file / fields | Figure |
|---|---|---|---|
| Fig. 1, §3.3 | twin appearance vs organ exposure | rendered from the twin; no result row | `docs/figs/fig_teaser.png` |
| — (extra visual) | same canopy: render, exposure, translucent-leaf view | rendered from the twin; no result row | `docs/figs/fig_hero.png` |
| Fig. 2 | pipeline | schematic | `docs/figs/fig_pipeline.png` |
| Table S1 (supplement) | experiment matrix | settings in `configs/` | — |
| Fig. 3, §4.1 | boll-class daily-integral validation | `results/paired/paired.json`: `per_boll_error` (working/reference WAPE and P95); all-organ sweep and timing in `results/daily/daily.json` | `docs/figs/fig_daily.pdf` |
| Fig. 4, Table I, §4.2 | single-sun beam-visible projected area by height band (E1) | `results/e1/e1.json`: `cases[].suns[].bands[].frac`; `rows[]` has `top_frac_hi/lo`, `bottom_frac_hi/lo`, `ratio_hi/lo` | `docs/figs/fig_flip_film.pdf` |
| Fig. 5, Table II, §4.3 | fixed-canopy season (E2) | `results/e2/e2.json:rows[]`: `leaf_dose_per_m2`, `boll_dose_per_m2`, `low_sun_share`, `top_bottom_ratio`, `max_elev` | `docs/figs/fig_season.pdf` |
| Fig. 6, §4.3 | season at 3-day sampled dates (E8), sensitivity | `results/e8/e8.json:scenarios[]` (`season_boll`, `boll_share_below30`, `boll_last30_share`, `rows`); `results/e8/sens.json:summary` | `docs/figs/fig_season_curve.pdf` |
| Table III, §4.4 | paired defoliation analysis and noon-vs-full-day selection | `results/e3/e3.json:rows[]`; `results/paired/paired.json`: `absolute_gain`, `relative_gain`, `per_boll_error`, `concentration`; robustness in `results/robustness/paired_2024-09-30.json`; selection in `results/snapshot/snapshot.json` | — |
| Table S16, Fig. S6, Table S17, §4.4 | 288-px comparison and direction-sampling budget | `results/snapshot/snapshot.json`; `results/snapshot/snapshot_table.csv`; `results/snapshot/sampling_budget.json` | `docs/figs/fig_sampling_budget.pdf` |
| Fig. S7, §4.4 | single-boll missed example | `results/snapshot/example_boll.json` | `docs/figs/fig_example_boll.pdf` |
| Supplementary Fig. S3, §4.5 | real scan vs twin (E6) | `results/scans/profiles.json`, `image_scale.json`, `blobs.json`, `pada.json`; `results/calib/width.json` | `docs/figs/fig_real_twin.pdf` |
| Supplementary Fig. S4, §4.6 | PADA classes and boll exposure (E4) | `results/e4/e4.json:rows[]`, `summary`; `results/e4/spread.json` | `docs/figs/fig_pada.pdf` |
| §4.1 | raster vs ray-traced reference (E5) | `results/e5/e5.json:summary` (`ratio_min`, `ratio_max`, `wape_max`, `spearman_min`), `rows[]` | — |
| §4.1 | resolution/runtime sensitivity (E9) | `results/e9/e9.json:summary`, `rows[]` | — |
| §5 | diffuse sky (E7) | `results/e7/e7.json:rows[]`: `diffuse_share`, `boll_diffuse_share`, `beam_tb`, `total_tb`, `bottom_uplift` | — |
| Limitations | 512 px sensitivity check | `results/v2/e1_res512.json`, `e3_res512.json`, `e8_res512.json`, `sensitivity.json` | — |
| §3.1 | crown-width calibration | `results/calib/width.json` | — |

`results/scans/` contains derived statistics only; the Crops3D point clouds and the field image are
not redistributed (see `DATA_SOURCES.md`). The 2024 weather record needed for E8 is also not
redistributed; source and checksum are in `DATA_SOURCES.md`.

## Field names and definitions

- **Visible projected area** `A_o^vis(h)`: projected area of organ `o` that survives the depth test
  when viewed along the sun direction at time step `h`. Occlusion is included; under the orthographic
  projection one pixel is a constant area. It is a projected area, not the geometric surface area.
- **Organ dose** `D_o = Σ_h I(el_h) · A_o^vis(h) · Δt_h` (m²·h). `I` is Meinel clear-sky direct
  irradiance normalized to the extraterrestrial value (zenith 0.70, about 0.42 at 15°); `Δt_h` is in
  hours (15 min = 0.25 h).
- **Per-area exposure** `e_o = D_o / A_o` (h), with `A_o` the geometric organ area.
- **Band ratio** (Table II, E1): `Σ_{o in band} A_o^vis / Σ_{o in band} A_o` for leaves. It is a
  projected-area ratio, not the fraction of leaf surface that is lit.
- **`leaf_dose_per_m2`, `boll_dose_per_m2`**: class total dose divided by class total geometric area
  (h), i.e. area-weighted mean, not a mean of per-organ values.
- **`total_dose`**: sum of `D_o` over all organs of the 14-plant scene (2 rows × 7 plants), per day
  (m²·h); not a per-plant value.
- **`low_sun_share`** (E2): leaf exposure from solar elevations below 30° divided by total leaf
  exposure; an exposure share, not a time share.
- **`top_bottom_ratio`** (E2): top-decile divided by bottom-decile per-area leaf exposure.
- **`boll_share_below30`** (E8): boll exposure below 30° divided by total boll exposure, using the
  boll class itself.
- **`season_boll`** (E8): `Σ_days boll_dose_per_m2(day) · step_days` (h·d). The boll set changes from
  day to day; it is not the lifetime of one tracked boll. `last30_window` is 2024-09-01 to 2024-09-30
  (3-day step).
- **Defoliation 60%**: removes 60% of leaf *organs* (oldest first), not 60% of leaf area. E3's
  baseline is `d0_t15` on 30 July 2024.
- **Daily-integral benchmark**: `results/daily/daily.json` integrates the 30 July 2024 15-minute
  path for `d0_t15` and `d60_t15` from 288 px (and the other raster resolutions) against a 1024 px
  Cycles first-hit reference. `wape` = `Σ|ref − ours| / Σref` over all organs; `median_rel`/`p95_rel`
  use organs with daily dose at least four reference pixels times the summed weight. The lowest-decile
  miss rate uses bolls in the lowest 10% of reference daily exposure with zero raster daily exposure.
- **Paired defoliation**: `results/paired/paired.json` uses the same 210 bolls in both canopies. The
  primary metric is the absolute gain `Δ = D_boll_defol − D_boll_intact` (m²·h, and divided by boll
  area in h); the relative gain is auxiliary and is defined only for the 209 bolls with positive
  intact exposure. A boll is resolved positive when both Δ1024 and Δ2048 exceed the 4-pixel absolute
  daily-dose tolerance; the per-boll numerical tolerance `max(|Δ288 − Δ1024|, |Δ1024 − Δ2048|)` is a
  diagnostic. The `results/robustness/paired_2024-09-30.json` file repeats the same definitions on
  30 September. `results/snapshot/snapshot.json` reports the pre-specified top-21 selection task for
  the full-day and noon snapshot candidates on both dates.
- **E5/E9 accuracy**: organ relative error `|A_ref − A_raster| / max(A_ref, A_raster)`; WAPE =
  `Σ|A_ref − A_raster| / ΣA_ref`; `total_ratio = ΣA_ref / ΣA_raster`. Median, P95 and rank correlation
  use organs with `max(A_ref, A_raster) ≥ 4 px`; WAPE uses all organs. E5 is 512 px raster against a
  512 px Cycles reference (12 canopy–sun pairs); E9 uses a 1024 px reference on the base canopy at
  three solar elevations with raster resolutions 64–512 px.
- **E7 diffuse**: `diffuse_share` is the diffuse share of the dose summed over all organs;
  `boll_diffuse_share` is the same share restricted to bolls. In the base canopy these are 25% and
  23%, respectively. The sky is a 6 × 12 isotropic hemisphere sample with `kd = 0.2`
  (diffuse irradiance 0.25 × direct beam on a horizontal surface), 1 h sun step.

## Tables and figures

- Table I values are in `results/e1/e1.json`, `cases[].suns[].bands[]` (8 bands × 4 elevations),
  with the paper's high/low summaries in `rows[]`.
- Table II values are the three `rows[]` entries of `results/e2/e2.json` (date field `2024-06-30`,
  `2024-07-30`, `2024-09-30`).
- Table III is the paired defoliation table in `results/paired/paired.json` together with the E3
  canopy-total and per-unit-area fields in `results/e3/e3.json`; its panel (b) uses
  `results/snapshot/snapshot.json`. `results/snapshot/snapshot_table.csv` is the compact 1024/2048
  verification table; `results/snapshot/sampling_budget.json` is the N-direction curve.
- Supplementary Fig. S3/S4 are the real-twin and PADA figures; Supplementary Fig. S5 is the E7 sky
  profile; Supplementary Fig. S6/S7 are the
  sampling budget and the missed-boll example. The main-paper Figs. 1–6 and the supplementary
  figures are generated artifacts under `docs/figs/`. `tools/make_figs.py` rebuilds them;
  `tools/make_paired_table.py` writes the Table III values from `results/paired/paired.json`;
  `tools/make_snapshot_table.py` writes the compact 288-px reference-verification table.
