# GroIMP cotton model files

`Model.rgg` and `parameters.rgg` are the rule-based cotton model used in the
paper. They follow the same organ grammar as `clb/geometry.py` (apical/sympodial
growth, five boll stages, oldest-leaf defoliation); the Python twin is the
headless implementation used for the experiments.

- Run `init()` in GroIMP, then `day()` repeatedly; `run` continues until no
  apical rule remains (main stem stopped at `TOPPING_NODE`).
- The RGG parameter file carries the *pre-calibration* defaults (`BRANCH_LEN
  0.055`, `INTERNODE 0.045`). The paper's calibrated twin uses `branch_len
  0.085` and `internode_len 0.0425` in `configs/*.yaml` so that crown radius is
  0.334 m, LAI 3.85 and height 0.78 m at 1250 °C·d.
- Blender is used for rendering and for the independent ray-traced first-hit visibility references
  (E5/E9). The direct-beam exposure in the main experiments is computed in Python; Blender does not
  compute that exposure quantity.
