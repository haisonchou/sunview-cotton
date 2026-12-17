# Result files and experiment reports

This directory contains the machine-readable result files for the paper and, under
[`reports/`](reports/README.md), the English experiment reports.

- The JSON files are the authoritative records; they contain the full per-row data and settings.
- The report tables are rounded summaries. See [`reports/README.md`](reports/README.md) for the
  report index.
- The [Experiment index](../README.md#experiment-index) on the repository home page gives one headline
  result and links for each experiment.
- Field definitions and the paper-item-to-file mapping are in
  [`docs/RESULTS_GUIDE.md`](../docs/RESULTS_GUIDE.md).

E1–E3 can be rerun with the `clb` package; E5, E9, the daily benchmark, paired, snapshot,
sampling-budget and missed-boll analysis, the 30 September robustness run, the table generators and
the viewport audit can be rerun with the public drivers under `tools/` (Blender 5.3 for the
ray-traced reference). The remaining experiments are
provided as artifacts. See [`docs/REPRODUCIBILITY.md`](../docs/REPRODUCIBILITY.md).
