"""E5: cross-check the rasteriser against a ray tracer.

The dose in this project comes from a z-buffer rasteriser.  For the paper we need
the *same geometric quantity* from an independent renderer: Cycles, one sample,
no bounces, every organ painted with its index encoded in RGB (see
`blender/render_id.py`).  Decoding the image gives the projected area of each
organ that the beam reaches, exactly what `budget.beam_area` computes.

Agreement is reported three ways, because they fail differently:

* `total_ratio`   -- canopy-level bias (a calibration error would show here);
* `median_rel`    -- the typical organ (discretisation noise shows here);
* `spearman`      -- does the ranking of organs survive?  A paper that only needs
  "which organs are lit" is safe even when absolute areas differ a little.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image


def decode_id(path: str | Path) -> np.ndarray:
    """Decode an index image to an (H, W) int array; -1 for background."""
    img = np.asarray(Image.open(path).convert("RGBA")).astype(np.int32)
    rgb, alpha = img[:, :, :3], img[:, :, 3]
    idx = np.round(rgb[:, :, 0] / 255.0 * 255).astype(np.int32) * 256 \
        + np.round(rgb[:, :, 1] / 255.0 * 255).astype(np.int32)
    idx[alpha < 128] = -1
    return idx


def organ_areas(path: str | Path, extent_m: float, n_organs: int) -> np.ndarray:
    """Per-organ projected area in m2 from an index image."""
    idx = decode_id(path)
    res = idx.shape[0]
    px = (extent_m / res) ** 2
    counts = np.bincount(idx[idx >= 0].ravel(), minlength=n_organs)
    return counts[:n_organs] * px


def metrics(ours: np.ndarray, ref: np.ndarray, min_area: float = 0.0) -> dict:
    """Agreement metrics between two per-organ area vectors.

    Definitions used by E5/E9 and the paper:

    * a pixel area is `extent**2 / res**2`; an organ enters the
      median/p95/Spearman set when `max(ours, ref) >= 4 px`;
    * per-organ relative error is `|ref - ours| / max(ref, ours, eps)`, so a
      zero area on either side is a 100% difference, not a division by zero;
    * `wape = sum(|ref - ours|) / sum(ref)` (area-weighted, reference total);
    * `total_ratio = sum(ref) / sum(ours)`.

    The zero-area and below-threshold counts are returned so a figure can show
    which organs a quantile represents.
    """
    ours = np.asarray(ours, float)
    ref = np.asarray(ref, float)
    any_area = (ours > 0) | (ref > 0)
    if not any_area.any():
        return {"n_organs": 0, "n_organs_all": 0, "n_below_min_area": 0,
                "n_zero_ref": 0, "n_zero_ours": 0, "n_zero_both": 0}

    max_area = np.maximum(ours, ref)
    keep = any_area & (max_area >= min_area)
    rel = np.abs(ref[keep] - ours[keep]) / np.maximum(max_area[keep], 1e-12)
    rho = float("nan")
    if keep.sum() > 2:
        rho = float(np.corrcoef(_rank(ours[keep]), _rank(ref[keep]))[0, 1])
    wape = float(np.abs(ref - ours).sum() / max(ref.sum(), 1e-12))
    zero_ref = (ref <= 0) & (ours > 0)
    zero_ours = (ours <= 0) & (ref > 0)
    return {
        "n_organs": int(keep.sum()),
        "n_organs_all": int(any_area.sum()),
        "n_below_min_area": int((any_area & ~keep).sum()),
        "n_zero_ref": int(zero_ref.sum()),
        "n_zero_ours": int(zero_ours.sum()),
        "n_zero_both": int(((ours <= 0) & (ref <= 0)).sum()),
        "total_ours": round(float(ours.sum()), 6),
        "total_ref": round(float(ref.sum()), 6),
        "total_ratio": round(float(ref.sum() / max(ours.sum(), 1e-12)), 4),
        "median_rel": round(float(np.median(rel)), 4) if len(rel) else None,
        "p95_rel": round(float(np.percentile(rel, 95)), 4) if len(rel) else None,
        "spearman": round(rho, 4) if rho == rho else None,
        "wape": round(wape, 4),
    }


def _rank(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), float)
    ranks[order] = np.arange(len(x), dtype=float)
    return ranks


def load_sidecar(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
