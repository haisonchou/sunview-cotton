"""Solar geometry: pins, monotonicity, and path bookkeeping."""

import pytest

from clb import solar

SITE = solar.Site("shihezi", 44.2, 87.3, 8.0)


def test_solar_noon_pins():
    noon, elev = solar.solar_noon("2024-06-30", SITE)
    assert noon == pytest.approx(14.24, abs=0.05)
    assert elev == pytest.approx(68.97, abs=0.2)


def test_afternoon_elevations_decrease():
    doy = solar.day_of_year("2024-06-30")
    es = [solar.solar_position(doy, h, SITE.lat, SITE.lon, SITE.tz)[0]
          for h in (14.24, 15.0, 16.0, 17.0, 18.0, 19.0)]
    assert all(a > b for a, b in zip(es, es[1:]))


def test_equinox_noon_is_latitude_complement():
    _, elev = solar.solar_noon("2024-03-20", SITE)
    assert elev == pytest.approx(90 - SITE.lat, abs=1.5)


def test_azimuth_is_south_at_noon_and_turns_west():
    doy = solar.day_of_year("2024-06-30")
    _, az_morning = solar.solar_position(doy, 8.5, SITE.lat, SITE.lon, SITE.tz)
    _, az_noon = solar.solar_position(doy, 14.24, SITE.lat, SITE.lon, SITE.tz)
    _, az_evening = solar.solar_position(doy, 19.0, SITE.lat, SITE.lon, SITE.tz)
    assert az_morning < 120          # east / north-east
    assert az_noon == pytest.approx(180.0, abs=1.0)
    assert az_evening > 240          # west / north-west
    # independent cross-check: the pilot computed 275.1 deg at 29.0 deg elevation
    assert az_evening == pytest.approx(275.1, abs=1.0)


def test_sun_path_weights_and_horizon_cut():
    path = solar.sun_path("2024-09-30", SITE, step_min=15.0, min_elev=3.0)
    assert len(path) > 20
    assert min(s.elev for s in path) >= 3.0
    assert sum(s.weight_h for s in path) == pytest.approx(0.25 * len(path))
    # late September at 44 N never gets high sun
    assert max(s.elev for s in path) < 50.0


def test_row_bearing_rotates_azimuth():
    a = solar.Site("a", 44.2, 87.3, 8.0, row_bearing_deg=90)
    b = solar.Site("b", 44.2, 87.3, 8.0, row_bearing_deg=0)
    assert a.relative_azimuth(180.0) == pytest.approx(180.0)
    assert b.relative_azimuth(180.0) == pytest.approx(270.0)
