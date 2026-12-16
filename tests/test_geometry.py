"""Canopy generator: determinism, plausible ranges, and the density caveat."""

import numpy as np
import pytest

from clb import geometry


def test_deterministic_for_a_seed():
    p = geometry.Params(topping_node=15, seed=3)
    a = geometry.build_canopy(p, 1250.0)
    b = geometry.build_canopy(p, 1250.0)
    assert len(a) == len(b)
    assert all(x.kind == y.kind for x, y in zip(a, b))
    assert all((x.verts == y.verts).all() for x, y in zip(a, b))


def test_topping_reduces_organs_and_height():
    full = geometry.build_canopy(geometry.Params(topping_node=18, seed=0), 1250.0)
    topped = geometry.build_canopy(geometry.Params(topping_node=12, seed=0), 1250.0)
    assert len(topped) < len(full)
    assert geometry.canopy_height(topped) < geometry.canopy_height(full)


def test_defoliation_removes_oldest_leaves_first():
    o0 = geometry.build_canopy(geometry.Params(defoliation=0.0, seed=0), 1250.0)
    o6 = geometry.build_canopy(geometry.Params(defoliation=0.6, seed=0), 1250.0)
    z0 = min(o.verts[:, 2].mean() for o in o0 if o.kind == "leaf")
    z6 = min(o.verts[:, 2].mean() for o in o6 if o.kind == "leaf")
    assert len([o for o in o6 if o.kind == "leaf"]) < len([o for o in o0 if o.kind == "leaf"])
    assert z6 > z0


def test_plot_area_is_area_per_plant_times_plants():
    p = geometry.Params(density=18.0, row_spacing=0.76, n_rows=2, n_per_row=7)
    assert geometry.ground_area(p) == pytest.approx(14 / 18.0)


def test_leaf_area_and_lai_in_realistic_range():
    p = geometry.Params(topping_node=15, seed=0)
    organs = geometry.build_canopy(p, 1250.0)
    tris, tri_organ = geometry.to_triangles(organs)
    ta = 0.5 * np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]),
                              axis=1)
    is_leaf = np.array([o.kind == "leaf" for o in organs])
    leaf_area = float(ta[is_leaf[tri_organ]].sum())
    lai = leaf_area / geometry.ground_area(p)
    assert 2.0 < lai < 6.0, lai


def test_in_row_spacing_follows_density():
    p = geometry.Params(density=12.0, row_spacing=0.76)
    assert geometry.in_row_spacing(p) == pytest.approx(1 / (12 * 0.76))

def test_crown_radius_grows_with_branch_length():
    p1 = geometry.Params(topping_node=15, seed=0, branch_len=0.055)
    p2 = geometry.Params(topping_node=15, seed=0, branch_len=0.100)
    r1 = geometry.crown_radius(geometry.build_canopy(p1, 1250.0), p1)
    r2 = geometry.crown_radius(geometry.build_canopy(p2, 1250.0), p2)
    assert r2["cross_row"] > r1["cross_row"] > 0.1
    assert 0.0 < r1["closure_ratio"] < r2["closure_ratio"]
