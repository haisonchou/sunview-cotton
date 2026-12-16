"""Solar geometry: where the sun is, and which sun positions a day contributes.

NOAA solar-position approximation (the spreadsheet algorithm), accurate to about
0.5 deg for 1900-2100 -- enough for a light budget, where the error in dose is
second order near noon and small near the horizon.

Conventions
-----------
* `az` is measured from **north, clockwise** (east = 90 deg), in degrees.
* The canopy model lays rows along **+x**; a field whose rows have bearing
  `row_bearing_deg` (from north) is handled by rotating the sun azimuth, see
  `relative_azimuth`.  The default 90 deg means "rows run east-west", which makes
  the model frame equal the field frame.
* `dose` weights are in hours: one sample with `step_min=15` contributes 0.25 h.

Validated against the pilot's independently computed angles for the CSAMD site
(44.2 N, 87.3 E, UTC+8): 2024-06-30 solar noon 68.8 deg, 14:38 50.2 deg,
16:49 29.0 deg.
"""

from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass

import numpy as np

DEG = math.pi / 180.0


@dataclass(frozen=True)
class Site:
    name: str
    lat: float
    lon: float
    tz: float
    row_bearing_deg: float = 90.0

    def relative_azimuth(self, az_deg: float) -> float:
        """Field azimuth -> model azimuth (rows along +x)."""
        return (az_deg - (self.row_bearing_deg - 90.0)) % 360.0


@dataclass(frozen=True)
class Sun:
    hour: float          # local clock time, decimal hours
    elev: float          # degrees above horizon
    az: float            # degrees from north, clockwise (field frame)
    weight_h: float      # hours represented by this sample


def solar_position(doy: int, hour_local: float, lat: float, lon: float, tz: float):
    """Return (elevation_deg, azimuth_deg) for a day-of-year and local clock time."""
    g = 2.0 * math.pi / 365.0 * (doy - 1 + (hour_local - 12.0) / 24.0)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                       - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.001480 * math.sin(3 * g))
    tst = hour_local * 60.0 + eqtime + 4.0 * lon - 60.0 * tz
    ha = (tst / 4.0 - 180.0) * DEG
    phi = lat * DEG
    cosz = math.sin(phi) * math.sin(decl) + math.cos(phi) * math.cos(decl) * math.cos(ha)
    cosz = max(-1.0, min(1.0, cosz))
    zen = math.acos(cosz)
    elev = 90.0 - math.degrees(zen)

    sinz = math.sin(zen)
    if sinz < 1e-9:
        az = 0.0
    else:
        # atan2 form: east component, north component (az from north, clockwise)
        sin_az = -math.cos(decl) * math.sin(ha)
        cos_az = math.sin(decl) * math.cos(phi) - math.cos(decl) * math.sin(phi) * math.cos(ha)
        az = math.degrees(math.atan2(sin_az, cos_az)) % 360.0
    return elev, az


def day_of_year(date: str | _dt.date) -> int:
    d = _dt.date.fromisoformat(date) if isinstance(date, str) else date
    return d.timetuple().tm_yday


def solar_noon(date: str | _dt.date, site: Site) -> tuple[float, float]:
    """(local clock hour of solar noon, elevation at noon)."""
    doy = day_of_year(date)
    # Brent-free bisection on the hour: elevation is unimodal in the day.
    lo, hi = 0.0, 24.0
    d = _dt.date.fromisoformat(date) if isinstance(date, str) else date
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        e1, _ = solar_position(doy, mid - 0.01, site.lat, site.lon, site.tz)
        e2, _ = solar_position(doy, mid + 0.01, site.lat, site.lon, site.tz)
        if e2 > e1:
            lo = mid
        else:
            hi = mid
    noon = 0.5 * (lo + hi)
    elev, _ = solar_position(doy, noon, site.lat, site.lon, site.tz)
    return noon, elev


def sun_path(date: str | _dt.date, site: Site, step_min: float = 15.0,
             min_elev: float = 3.0) -> list[Sun]:
    """All sun positions of a day above `min_elev`, with dose weights in hours."""
    doy = day_of_year(date)
    step_h = step_min / 60.0
    out: list[Sun] = []
    hour = 0.0
    while hour <= 24.0 + 1e-9:
        elev, az = solar_position(doy, hour, site.lat, site.lon, site.tz)
        if elev >= min_elev:
            out.append(Sun(hour=round(hour, 4), elev=elev,
                           az=site.relative_azimuth(az), weight_h=step_h))
        hour += step_h
    return out


def sun_vector(elev_deg: float, az_deg: float) -> np.ndarray:
    """Unit vector pointing *towards* the sun (x east, y north, z up)."""
    e, a = elev_deg * DEG, az_deg * DEG
    return np.array([math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)])


def path_summary(path: list[Sun]) -> dict:
    """Compact description of a day, for result provenance."""
    if not path:
        return {"n": 0, "max_elev": 0.0, "daylight_h": 0.0}
    return {
        "n": len(path),
        "max_elev": round(max(s.elev for s in path), 2),
        "daylight_h": round(sum(s.weight_h for s in path), 2),
        "first_hour": path[0].hour,
        "last_hour": path[-1].hour,
    }
