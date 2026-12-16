"""Diffuse sky: what the direct-beam-only budget leaves out.

The instrument so far integrates the sun.  A canopy also intercepts the sky, and
for the lower organs that is not a small correction -- the sky is unobstructed
where the sun is not.  We add it the same way the beam is added: sample the upper
hemisphere, rasterise the canopy from each direction, and integrate

    S_o = sum_k A_o^proj(omega_k) * dOmega_k          [m2 sr]
    diffuse_dose_o = sum_t (D_h(t) / pi) * S_o * dt

with `D_h` the diffuse horizontal irradiance.  For an unobstructed horizontal
patch `S = A * pi`, so `S/pi` is an effective area comparable to `A^proj` -- the
two doses add directly.

`kd` is the diffuse fraction of global horizontal irradiance; a clear sky is
about 0.2, which gives `D_h = 0.25 * B_h`.
"""

from __future__ import annotations

import math

import numpy as np

from . import budget, solar


def hemisphere_dirs(n_theta: int = 6, n_phi: int = 12) -> list[dict]:
    """Equal-solid-angle samples of the upper hemisphere.

    `cos(theta)` is split into `n_theta` equal bands, so every sample carries the
    same solid angle `2*pi/n_theta/n_phi`.
    """
    d_omega = 2.0 * math.pi / (n_theta * n_phi)
    out = []
    for i in range(n_theta):
        c0, c1 = i / n_theta, (i + 1) / n_theta          # cos(theta) band
        c = 0.5 * (c0 + c1)
        elev = math.degrees(math.asin(c))
        for j in range(n_phi):
            az = 360.0 * (j + 0.5) / n_phi
            out.append({"elev": elev, "az": az, "solid_angle": d_omega})
    return out


def sky_area(sample, n_theta: int = 6, n_phi: int = 12, res: int = 256,
             extent_m: float = 1.6) -> np.ndarray:
    """Per-organ sky integral S_o (m2 sr) by rasterising the hemisphere."""
    dirs = hemisphere_dirs(n_theta, n_phi)
    S = np.zeros(len(sample.organs))
    for d in dirs:
        S += budget.beam_area(sample, d["elev"], d["az"], res=res,
                              extent_m=extent_m) * d["solid_angle"]
    return S


def diffuse_dose(sample, path: list[solar.Sun], S: np.ndarray,
                 kd: float = 0.2, weighting: str = budget.DEFAULT_WEIGHTING) -> np.ndarray:
    """Per-organ diffuse dose, in the same units as `budget.dose`."""
    if not 0.0 <= kd < 1.0:
        raise ValueError("kd must be in [0, 1)")
    ratio = kd / (1.0 - kd)                    # D_h / B_h
    total = 0.0
    for s in path:
        b_h = budget.beam_weight(s.elev, weighting) * math.sin(math.radians(s.elev))
        total += ratio * b_h * s.weight_h
    return (total / math.pi) * S


def bands(sample, dose: np.ndarray, step: float = 0.10) -> list[dict]:
    """Same band table as budget._bands, exposed for the diffuse comparison."""
    return budget._bands(sample, dose, step)
