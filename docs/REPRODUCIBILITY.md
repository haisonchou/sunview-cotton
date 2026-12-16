# Reproducibility

## What this review copy contains

- The core Python package `clb` (geometry, orthographic instance-ID rasterizer, solar geometry, light
  budget, weather module, CLI), the experiment configurations, the RGG growth rules and the Blender
  scene scripts.
- The tests, the result JSON files (`results/`), the paper figures (`docs/figs/`) and the day-arc
  video (`media/`).
- English experiment reports (`results/reports/`), one per experiment, with an index.
- The single supplementary PDF.

Not included: the internal experiment-driver and figure-building scripts (`tools/`), the paper
sources, the internal Chinese working reports and their generator, and all third-party raw datasets.
The result files, figures and English reports are provided as the artifacts behind the paper.

## Environment

- Python 3.10 or newer (the results were produced with Python 3.12); NumPy, PyYAML, Matplotlib and
  Pillow are installed by `pip install -e ".[dev]"`.
- `scipy` (optional extra `analysis`) is only needed for scan-summary paths; `imageio-ffmpeg`
  (optional extra `video`) only for video encoding. Neither is required for the commands below.
- Blender 5.3.x is optional: the scripts under `blender/` document how the Cycles ID/dose renders
  were produced, but there is no runnable driver for them in this copy.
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

## Provided as artifacts

The drivers for the remaining experiments were internal and are not included. Their results are
nevertheless in `results/` with the full per-row data and settings:

- E4 (`results/e4/e4.json`, `spread.json`), E5 (`results/e5/e5.json`), E7 (`results/e7/e7.json`),
  E8 (`results/e8/e8.json`, `sens.json`), E9 (`results/e9/e9.json`);
- crown-width calibration (`results/calib/width.json`);
- scan summaries (`results/scans/*.json`);
- 512-pixel sensitivity checks (`results/v2/*.json`);
- human-readable English reports for each experiment (`results/reports/`);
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
