# Reproducibility

## What this review copy contains

- The core Python package `clb` (geometry, orthographic instance-ID rasterizer, solar geometry, light
  budget, weather module, CLI), the experiment configurations, the RGG growth rules and the Blender
  scene scripts.
- The tests, the result JSON files (`results/`), the paper figures (`docs/figs/`) and the day-arc
  video (`media/`).
- English experiment reports (`results/reports/`), one per experiment, with an index.
- The minimal public drivers under `tools/` for the E5/E9 checks, the 30 July daily benchmark,
  paired/snapshot/sampling/missed-boll analysis, viewport audit and figure generation.
- The single supplementary PDF.

Not included: the remaining internal workflow scripts, the paper sources, the internal Chinese
working reports and their generator, and all third-party raw datasets. The result files, figures and
English reports are provided as the artifacts behind the paper.

## Environment

- Python 3.10 or newer (the results were produced with Python 3.12); NumPy, PyYAML, Matplotlib and
  Pillow are installed by `pip install -e ".[dev]"`.
- `scipy` (optional extra `analysis`) is only needed for scan-summary paths; `imageio-ffmpeg`
  (optional extra `video`) only for video encoding. Neither is required for the commands below.
- Blender 5.3.x is needed for the E5/E9/daily public drivers that produce Cycles object-ID renders.
  Put `blender` on PATH or set the `BLENDER` environment variable; the pure-Python CLI does not need
  Blender.
- GroIMP 3.0.0 is optional: `groimp/` contains the RGG growth rules used to define the twin; the
  Python package reimplements the same rules for the batch experiments.

Install and smoke-test:

```bash
python -m pip install -e ".[dev]"
python -m clb selftest
python -m pytest -q
```

## What can be rerun here

The `clb` CLI implements the three snapshot experiments (E1–E3) with pure Python/NumPy:

```bash
python -m clb e1 --config configs/e1_snapshot.yaml   --out results/e1/e1.json
python -m clb e2 --config configs/e2_season.yaml     --out results/e2/e2.json
python -m clb e3 --config configs/e3_management.yaml --out results/e3/e3.json
```

These commands overwrite the canonical result files; copy `results/` first if you want to compare
runs. E1–E3 require no Blender and no third-party data.

The CLI also provides `python -m clb sunpath` and `python -m clb export`; the latter exports a scene
for the Blender scripts in `blender/`.

With Blender on PATH or `BLENDER` set, the public drivers can rerun the ray-traced and daily checks:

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

`run_daily_benchmark.py` uses 15-minute steps, both the intact and 60%-defoliated canopies, a
1024-px and a 2048-px reference, and three timing repetitions per setting; it can take several
minutes. `analyze_paired.py` reads its output and computes absolute/relative paired differences,
per-boll errors and gain concentration. `analyze_snapshot.py` compares noon and full-day top-21
selection; it requires the date-scoped ID renders produced by `run_daily_benchmark.py` under
`out/daily/<date>/`. `make_snapshot_table.py` writes the 1024/2048-verified 288-px comparison;
`analyze_sampling_budget.py` recomputes the N-direction curve from the configurations without
needing the ID renders; `analyze_example_boll.py` profiles the fixed-rule missed boll and needs the
30 July 1024-px ID renders. `make_paired_table.py` writes the Table III CSV/LaTeX from
`results/paired/paired.json`. `make_figs.py` rebuilds the main-paper and supplementary figures from
`results/`.

## Provided as artifacts

The remaining experiment drivers (E4, calibration and scan extraction) were internal and are not
included. Their results are nevertheless in `results/` with the full per-row data and settings:

- E4 (`results/e4/e4.json`, `spread.json`), E7 (`results/e7/e7.json`), and E8
  (`results/e8/e8.json`, `sens.json`);
- crown-width calibration (`results/calib/width.json`);
- scan summaries (`results/scans/*.json`);
- 512-pixel sensitivity checks (`results/v2/*.json`);
- English experiment reports for each experiment (`results/reports/`);
- all paper figures (`docs/figs/`) and the day-arc video (`media/supplementary.mp4`).

Each result JSON records the settings actually used: the config path and hash, the beam raster
settings, the dates/sun positions and any experiment-specific assumptions (for example
`results/e8/e8.json` has an `assumption` block). `docs/RESULTS_GUIDE.md` maps paper items to result
fields.

## Third-party inputs

No third-party raw dataset is in this copy. Details, sources and checksums are in
`docs/DATA_SOURCES.md`:

- Crops3D point clouds (CC BY 4.0): only derived statistics in `results/scans/` are included.
- 2024 weather record: not included; it must be obtained from the cited source for any E8 rerun.
- Field image used for the scan/image-scale checks: not included; only derived measurements are
  included.

## Provenance fields

Every result JSON records the config path and a config hash, package version, Python/NumPy versions
and a short `git` hash. The `git` hash is a label from the development repository; the review copy's
history was reset for anonymity, so those hashes need not correspond to commits here. The result
values themselves are the published artifact.
