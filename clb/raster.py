"""Software rasteriser: instance-ID buffer, z-buffer, optional parallel projection.

Two uses, one geometry:

* **camera views** (`ortho=False`) — pixel-aligned with the Blender renders, so an
  RGB frame and an exact per-organ label buffer share the same camera;
* **beam views** (`ortho=True`) — the sun is a *parallel* beam, so the projected
  area of every organ must not depend on its distance.  A perspective camera at
  finite distance biases far organs small; a parallel projection does not, and
  then one pixel is exactly `1/ppm^2` square metres, with no per-organ rescaling.

Provenance: adapted 2026-12-13 from `ICME/cotton_icme/cotton/render.py`
(the visibility-metric helpers there are not needed here and were dropped).

Conventions: camera looks down +z in camera coordinates; image y is down; a pixel
belongs to exactly one organ (no AA), which is what makes `cov` an exact area.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Camera:
    pos: np.ndarray
    target: np.ndarray
    up: np.ndarray | None = None
    fov_y_deg: float = 45.0

    def __post_init__(self):
        self.pos = np.asarray(self.pos, float)
        self.target = np.asarray(self.target, float)
        self.up = np.array([0.0, 0.0, 1.0]) if self.up is None else np.asarray(self.up, float)
        if abs(float(np.dot(_unit(self.up), _unit(self.target - self.pos)))) > 0.999:
            self.up = np.array([0.0, 1.0, 0.0])

    @property
    def distance(self) -> float:
        return float(np.linalg.norm(self.pos - self.target))


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def look_at(cam: Camera):
    """Return (R, t) mapping world -> camera coords (x right, y up, z forward)."""
    f = _unit(cam.target - cam.pos)
    up = cam.up
    if abs(float(np.dot(_unit(up), f))) > 0.999:
        up = np.array([0.0, 1.0, 0.0])
    r = _unit(np.cross(f, up))
    u = np.cross(r, f)
    R = np.stack([r, u, f])
    t = -R @ cam.pos
    return R, t


def pose_grid(azimuths, elevations, distances, target):
    """Cartesian product of spherical viewpoints around `target`.

    elevation 90 deg = straight down (nadir), 0 deg = horizontal.
    """
    out = []
    for az in azimuths:
        for el in elevations:
            for d in distances:
                a, e = math.radians(az), math.radians(el)
                off = d * np.array([math.cos(e) * math.cos(a),
                                    math.cos(e) * math.sin(a),
                                    math.sin(e)])
                out.append(Camera(np.asarray(target, float) + off, np.asarray(target, float)))
    return out


def beam_camera(centre, direction, distance: float = 10.0, fov_y_deg: float = 6.0) -> Camera:
    """Camera sitting along `direction` (unit vector), looking back at `centre`.

    Only used with `ortho=True`; the distance then affects nothing but the near
    plane, and the fov is ignored for projection.
    """
    return Camera(np.asarray(centre, float) + distance * _unit(np.asarray(direction, float)),
                  np.asarray(centre, float), fov_y_deg=fov_y_deg)


def render_id(tris: np.ndarray, tri_organ: np.ndarray, cam: Camera,
              width: int = 192, height: int = 192,
              near: float = 0.05, min_px2: float = 0.6,
              ortho: bool = False, ppm: float | None = None):
    """Rasterise triangles into an instance-ID buffer.

    Parameters
    ----------
    tris : (T, 3, 3) world-space triangles.
    tri_organ : (T,) organ index per triangle.
    ortho : use a parallel projection (beam).  Requires `ppm`.
    ppm : pixels per metre, only for `ortho`.

    Returns (idbuf, zbuf, cov) where `cov[i]` is the number of pixels organ i
    covers and one pixel is `1/ppm**2` m2 under `ortho`.
    """
    R, t = look_at(cam)
    empty = (np.full((height, width), -1, np.int32),
             np.full((height, width), np.inf), np.zeros(0, np.int32))
    if len(tris) == 0:
        return empty

    V = tris.reshape(-1, 3) @ R.T + t
    V = V.reshape(-1, 3, 3)

    z = V[:, :, 2]
    keep = np.all(z > near, axis=1)
    V, z = V[keep], z[keep]
    org = tri_organ[keep] if tri_organ is not None else None
    if len(V) == 0:
        return empty

    cx, cy = width / 2.0, height / 2.0
    if ortho:
        if ppm is None:
            raise ValueError("ortho projection needs ppm (pixels per metre)")
        X = V[:, :, 0] * ppm + cx
        Y = cy - V[:, :, 1] * ppm
    else:
        fx = 0.5 * width / math.tan(math.radians(cam.fov_y_deg) / 2.0)
        fy = fx
        X = V[:, :, 0] / z * fx + cx
        Y = cy - V[:, :, 1] / z * fy

    # signed area in pixels for culling
    area2 = ((X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0])
             - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0]))
    big = np.abs(area2) > 2.0 * min_px2
    X, Y, Z, org = X[big], Y[big], z[big], (org[big] if org is not None else None)
    if len(X) == 0:
        return empty

    idbuf = np.full((height, width), -1, np.int32)
    zbuf = np.full((height, width), np.inf)

    # painter's order does not matter thanks to the z-test
    for k in range(len(X)):
        x0, x1, x2 = X[k]
        y0, y1, y2 = Y[k]
        lo_x = max(int(math.floor(min(x0, x1, x2))), 0)
        hi_x = min(int(math.ceil(max(x0, x1, x2))), width - 1)
        lo_y = max(int(math.floor(min(y0, y1, y2))), 0)
        hi_y = min(int(math.ceil(max(y0, y1, y2))), height - 1)
        if lo_x > hi_x or lo_y > hi_y:
            continue
        xs = np.arange(lo_x, hi_x + 1)
        ys = np.arange(lo_y, hi_y + 1)
        px, py = np.meshgrid(xs + 0.5, ys + 0.5)

        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12:
            continue
        w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
        w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue
        zz = w0 * Z[k, 0] + w1 * Z[k, 1] + w2 * Z[k, 2]
        sub_z = zbuf[lo_y:hi_y + 1, lo_x:hi_x + 1]
        sub_id = idbuf[lo_y:hi_y + 1, lo_x:hi_x + 1]
        m = inside & (zz < sub_z)
        sub_z[m] = zz[m]
        if org is not None:
            sub_id[m] = org[k]

    n_org = int(tri_organ.max()) + 1 if (tri_organ is not None and len(tri_organ)) else 0
    cov = np.bincount(idbuf[idbuf >= 0].ravel(), minlength=n_org).astype(np.int64) \
        if n_org else np.zeros(0, np.int64)
    return idbuf, zbuf, cov
