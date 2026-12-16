# Results guide: from a paper item to its artifact

Every number in the paper maps to a JSON file under `results/`. The internal experiment-driver and
figure-building scripts are not part of this review copy; the result files and figures are the
distributed artifacts. The included `clb` package can rerun E1–E3 (see `REPRODUCIBILITY.md`). Result
files record the config path and hash, package version, Python/NumPy versions and a short `git` label
from the development repository (the review copy has a fresh history, so those labels need not be
commits here).

Human-readable English reports for the experiments are in `results/reports/`; they summarize the JSON
files, which remain authoritative and hold the per-row data.

## Paper item → file

| Paper item | What it reports | Result file / fields | Figure |
|---|---|---|---|
| Fig. 1, §3.3 | twin appearance vs organ exposure | rendered from the twin; no result row | `docs/figs/fig_teaser.png` |
| — (extra visual) | same canopy: render, exposure, translucent-leaf view | rendered from the twin; no result row | `docs/figs/fig_hero.png` |
| Fig. 2 | pipeline | schematic | `docs/figs/fig_pipeline.png` |
| Table I | experiment matrix | settings in `configs/` | — |
| Fig. 3, Table II, §4.2 | single-sun beam-visible projected area by height band (E1) | `results/e1/e1.json`: `cases[].suns[].bands[].frac`; `rows[]` has `top_frac_hi/lo`, `bottom_frac_hi/lo`, `ratio_hi/lo` | `docs/figs/fig_flip_film.pdf` |
| Fig. 4, Table III, §4.3 | fixed-canopy season (E2) | `results/e2/e2.json:rows[]`: `leaf_dose_per_m2`, `boll_dose_per_m2`, `low_sun_share`, `top_bottom_ratio`, `max_elev` | `docs/figs/fig_season.pdf` |
| Fig. 5, §4.3 | day-by-day season (E8), sensitivity | `results/e8/e8.json:scenarios[]` (`season_boll`, `boll_share_below30`, `boll_last30_share`, `rows`); `results/e8/sens.json:summary` | `docs/figs/fig_season_curve.pdf` |
| Fig. 6, Table IV, §4.4 | defoliation × topping (E3) | `results/e3/e3.json:rows[]`: `leaf_dose_per_m2`, `boll_dose_per_m2`, `total_dose`, `lai` | `docs/figs/fig_manage.pdf` |
| Fig. 7, §4.5 | real scan vs twin (E6) | `results/scans/profiles.json`, `image_scale.json`, `blobs.json`, `pada.json`; `results/calib/width.json` | `docs/figs/fig_real_twin.pdf` |
| Fig. 8, §4.6 | PADA classes and boll exposure (E4) | `results/e4/e4.json:rows[]`, `summary`; `results/e4/spread.json` | `docs/figs/fig_pada.pdf` |
| §4.1 | raster vs ray-traced reference (E5) | `results/e5/e5.json:summary` (`ratio_min`, `ratio_max`, `wape_max`, `spearman_min`), `rows[]` | — |
| §4.1, Table IV | resolution/runtime sensitivity (E9) | `results/e9/e9.json:summary`, `rows[]` | — |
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

- Table II values are in `results/e1/e1.json`, `cases[].suns[].bands[]` (8 bands × 4 elevations),
  with the paper's high/low summaries in `rows[]`.
- Table III values are the three `rows[]` entries of `results/e2/e2.json` (date field `2024-06-30`,
  `2024-07-30`, `2024-09-30`).
- Table IV is assembled from `results/e1/e1.json`, `results/e2/e2.json`, `results/e3/e3.json` and
  `results/e8/e8.json`; the paper's values are the derived fields named in the table.
- Figures are provided as generated artifacts under `docs/figs/`; the internal figure-building
  scripts are not included in this copy.
