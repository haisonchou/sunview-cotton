# blender/ -- rendering and ray-traced visibility references

Blender 5.3.x (Cycles) is used for three things:

- appearance and exposure visualisations of the calibrated twin;
- the independent first-hit visibility reference for the E5 and E9 validation;
- the scan-versus-twin comparison.

The canopy geometry, camera poses, organ areas and the direct-beam exposure values are computed on the
Python side (`clb/`). The Cycles object-ID reference is an independent check of first-hit visibility;
the exposure values in the main experiments are not computed by Cycles.

## Scripts

| Script | Purpose |
|---|---|
| `render_id.py` | Orthographic object-ID render from a sun direction (the E5/E9 reference). One sample, no bounces; each organ's index is encoded in RGB. |
| `render_rgb.py` | Headless appearance render, or an emissive "light X-ray" using per-organ dose values. |
| `hero.py` | Three-reading render of one canopy: RGB, dose and a translucent-leaf view of the internal organs. |
| `real_vs_twin.py` | Render a Crops3D scan and the twin with the same camera, sun, sky and ground. |

## Inputs

Export a scene with `python -m clb export` (add `--dose` for exposure values). The scene directory
contains `scene.obj`, `scene.mtl`, `organs.json`, `poses.json` and, when requested,
`dose_metrics.json`. Camera poses are the same parameters the NumPy rasterizer uses, so an RGB frame
and its instance-ID buffer stay pixel-aligned.

## Running

Set `BLENDER` to the Blender executable (or pass it explicitly), then, for example:

```bash
blender -b -P blender/render_id.py -- --scene out/scene_base --out out/id \
    --sun 69 --azimuth 135 --res 512 --extent 1.6
blender -b -P blender/render_rgb.py -- --scene out/scene_base --out out/rgb \
    --res 1024 --samples 64 --sun 69 --azimuth 135
blender -b -P blender/render_rgb.py -- --scene out/scene_base --out out/xray \
    --res 1024 --samples 64 --sun 69 --azimuth 135 --dose --leaf-alpha 0.35
```

The scans used by `real_vs_twin.py` are Crops3D point clouds (CC BY 4.0); they are not redistributed
with the repository. See `docs/DATA_SOURCES.md`.

## Notes

- Blender 5.3 emits deprecation warnings for some API calls used here; they do not affect the renders.
- Renders are written to `out/`; the figures used in the paper are under `docs/figs/`.
- Changing a camera parameter breaks the alignment with the ID buffer; `poses.json` and the Python side
  must be changed together.
