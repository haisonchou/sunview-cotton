"""Daily weather -> thermal time for the season run (E8).

The twin is calibrated in thermal time: tt = 600 °C·d on 15 June and 1250 °C·d on
30 September, the value at which the canopy matches the field (LAI 3.85, 0.78 m).
Measured daily air temperature gives the *shape* of development; we accumulate
growing degree days (base 12 °C, cotton) and rescale that curve onto the
calibrated range, so the endpoints still equal the E1-E3 canopy while the
trajectory is the measured one.

The record is the 2024 season of He et al. (Scientific Data, in press), archived
in this repo as `data/Weather.csv`, columns
`date, rain, wind, tmean, tmax, tmin, srad`.

    from clb.weather import gdd_lookup
    tt = gdd_lookup(csv_path, start, end, tt0=600, tt1=1250, base=12.0)
    tt(date(2024, 9, 30))   # 1250.0
"""

from __future__ import annotations

import csv
import hashlib
from datetime import date
from pathlib import Path

BASE_C = 12.0          # cotton base temperature
_COLS = (0, 4, 5)      # date, tmax, tmin -- by position, the header is not utf-8 clean


def load_daily(csv_path: str | Path) -> dict[date, tuple[float, float]]:
    """{date: (tmax, tmin)} for every row in the record."""
    out: dict[date, tuple[float, float]] = {}
    with open(csv_path, encoding="utf-8-sig", errors="replace", newline="") as f:
        rows = csv.reader(f)
        next(rows, None)
        for row in rows:
            if len(row) < 6:
                continue
            stamp = row[_COLS[0]].strip()
            if len(stamp) != 8 or not stamp.isdigit():
                continue
            d = date(int(stamp[:4]), int(stamp[4:6]), int(stamp[6:]))
            out[d] = (float(row[_COLS[1]]), float(row[_COLS[2]]))
    return out


def gdd_lookup(csv_path: str | Path, start: date, end: date,
               tt0: float = 600.0, tt1: float = 1250.0,
               base: float = BASE_C):
    """tt(date) from the measured season, rescaled so start->tt0 and end->tt1."""
    daily = load_daily(csv_path)
    days = sorted(d for d in daily if start <= d <= end)
    if not days or days[0] > start or days[-1] < end:
        raise ValueError(f"weather record does not cover {start} .. {end}")

    cum, total = {}, 0.0
    for d in days:
        tmax, tmin = daily[d]
        total += max(0.0, (tmax + tmin) / 2.0 - base)
        cum[d] = total
    if total <= 0:
        raise ValueError("non-positive seasonal GDD")

    def tt(day: date) -> float:
        if day <= start:
            return tt0
        if day >= end:
            return tt1
        # linear interpolation inside a day keeps the curve smooth for odd steps
        before = max(d for d in cum if d <= day)
        return tt0 + (tt1 - tt0) * cum[before] / total

    tt.total_gdd = total          # type: ignore[attr-defined]
    tt.n_days = len(days)         # type: ignore[attr-defined]
    return tt


def digest(csv_path: str | Path) -> str:
    return hashlib.sha256(Path(csv_path).read_bytes()).hexdigest()[:16]
