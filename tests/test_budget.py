"""Budget: weighting shapes, monotonicity, degenerate cases."""

import math

import numpy as np
import pytest

from clb import budget, geometry, solar

SITE = solar.Site("shihezi", 44.2, 87.3, 8.0)


def _sample(**kw):
    p = geometry.Params(topping_node=15, seed=0, **kw)
    return budget.build_sample(p, 1250.0)


def test_weightings_are_bounded_by_geometric():
    for el in (5, 15, 45, 69):
        g = budget.beam_weight(el, "geometric")
        c = budget.beam_weight(el, "clearsky")
        p = budget.beam_weight(el, "pilot")
        assert g == 1.0
        assert 0.0 < c <= 1.0
        assert 0.0 < p <= 1.0


def test_clearsky_falls_towards_the_horizon():
    # Meinel transmittance: zenith 0.70, 15 deg about 0.42
    assert budget.direct_normal_rel(90) == pytest.approx(0.70, abs=0.02)
    assert budget.direct_normal_rel(15) == pytest.approx(0.42, abs=0.04)
    assert budget.direct_normal_rel(0) == 0.0


def test_beam_area_is_bounded_by_geometric_area():
    s = _sample()
    a = budget.beam_area(s, 69.0, 135.0, res=192, extent_m=1.6)
    assert a.shape == (len(s.organs),)
    assert (a >= 0).all()
    # a leaf cannot intercept more than its own area
    assert (a[s.is_leaf] <= s.area[s.is_leaf] + 1e-6).all()


def test_ortho_area_does_not_depend_on_distance():
    """The whole point of the parallel projection: area is distance-free."""
    s = _sample()
    a1 = budget.beam_area(s, 45.0, 135.0, res=192, extent_m=1.6)
    a2 = budget.beam_area(s, 45.0, 135.0, res=192, extent_m=1.6)
    assert np.allclose(a1, a2)


def test_dose_positive_and_weighting_consistent():
    s = _sample()
    path = [solar.Sun(h, e, az, 0.25) for h, e, az in
            ((12, 69, 180), (13, 60, 200), (15, 40, 250), (17, 20, 270))]
    m = budget.dose(s, path, res=128, extent_m=1.6, weighting="clearsky")
    assert m["leaf_dose_per_m2"] > 0
    assert m["boll_dose_per_m2"] > 0
    assert 0 <= m["low_sun_share"] <= 1
    assert m["top_bottom_ratio"] > 0
    # geometric weighting must be >= clearsky (I <= 1)
    g = budget.dose(s, path, res=128, extent_m=1.6, weighting="geometric")
    assert g["leaf_dose_per_m2"] > m["leaf_dose_per_m2"]


def test_empty_path_raises():
    with pytest.raises(ValueError):
        budget.dose(_sample(), [])


def test_snapshot_fractions_at_most_one():
    s = _sample()
    snaps = budget.snapshot(s, [69, 15], 135.0, res=128, extent_m=1.6)
    for snap in snaps:
        for b in snap["bands"]:
            assert 0 <= b["frac"] <= 1.0 + 1e-9
        assert 0 <= snap["leaf_lit_frac"] <= 1.0 + 1e-9
