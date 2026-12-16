# Data sources, provenance and licenses

## Our material (MIT)

The Python package `clb`, the Blender scene scripts in `blender/`, the RGG rules in `groimp/`, and
the derived results, figures, video and English experiment reports are released under the MIT License
(`LICENSE`). Copyright is held by the anonymous authors during review. Internal experiment-driver
and figure-building scripts are not included.

No third-party raw dataset — the weather record, Crops3D point clouds or the field image — is stored
in this repository; only our derived results are included.

## Crops3D cotton scans (CC BY 4.0)

- Zhu, H. et al. *Crops3D: a diverse 3D dataset of plant structures.* Scientific Data 11, 1438 (2024).
  doi:10.1038/s41597-024-04290-0.
- Dataset: <https://huggingface.co/datasets/Voxel51/crops3d> (license: CC BY 4.0).
- The 176 cotton point clouds total about 9.4 GB and are **not** redistributed. This repository
  contains only derived summary statistics:
  - `results/scans/profiles.json` — crown/height quantiles and normalized vertical point-density profiles;
  - `results/scans/pada.json` — PADA angles extracted from boll tips (166 usable plants);
  - `results/scans/image_scale.json`, `results/scans/blobs.json` — image-scale and lint-size checks;
  - `results/e4/e4.json`, `results/e4/spread.json` — E4 grid and its comparison with the real distribution.
- The point-cloud processing and figure-composition scripts are internal and are not included;
  `blender/real_vs_twin.py` documents the rendering of the scan/twin comparison. The point clouds are
  not redistributed.
- Attribution required by CC BY 4.0: "Crops3D, Zhu et al., 2024, CC BY 4.0".

## 2024 weather record (third-party; not included)

- He, L. et al. *Comprehensive Climate, Soil, and Management Dataset for Cotton Irrigation in Xinjiang,
  China.* Scientific Data (2026). doi:10.1038/s41597-026-08656-4.
- The corresponding public data record is linked from that article (Figshare record 29250797,
  "Comprehensive Climate, Soil, Agronomic and Management Dataset for Data-Driven Cotton Irrigation in
  NW China"). The accompanying article is licensed CC BY-NC-ND 4.0; check the data record's own terms.
- The weather file is **not redistributed** in this repository. The E8 result is included as an
  artifact; the source file's checksum is recorded for reference:
  - SHA-256: `b10eeebef66b1be391970578f3ea9b5d30d1daa56684308bf4c1651420bdea42`
  - The first 16 hex characters (`b10eeebef66b1be3`) match `assumption.weather.sha256_16` in
    `results/e8/e8.json`.
  - Source file: 1981-01-01 to 2024-12-30, daily weather, 620 KB.
  - Columns (positional): date (YYYYMMDD), rain (mm/day), wind (km/d), daily mean temperature (°C),
    tmax (°C), tmin (°C), srad (MJ m⁻² day⁻¹).
  - E8 derives growing degree days (base 12 °C) from tmax/tmin and rescales the thermal-time axis so
    that 15 June is 600 and 30 September is 1250 °C·d; see `clb/weather.py` and
    `results/e8/e8.json` (`assumption`). Our derived GDD values are part of the paper's results.

## Field image (third-party)

The image-scale (GSD) and visible-lint size checks (E6, Sec. 4.5) use a field image from the visible
and multispectral photograph collection distributed with the dataset above (file `Cotton3T1.png`).
The image is **not** redistributed here. Only the derived measurements are included in
`results/scans/image_scale.json` and `results/scans/blobs.json`; the processing scripts are internal
and are not included.

## Site, management and cultivation parameters

The site (Changji, Xinjiang: 44.2°N, 87.3°E), row spacing and management information used for the
twin are from the 2024 record of He et al. (2026) above; the model settings live in
`configs/site.yaml`. The thermal-time, defoliation and topping scenarios are simulations, not field
experiments.

## Software not redistributed

Blender (5.3.x) and GroIMP (3.0.0) are external programs and are not included. Python dependencies
are declared in `pyproject.toml`. The day-arc video is provided as an artifact; its composition
scripts are internal and are not included.
