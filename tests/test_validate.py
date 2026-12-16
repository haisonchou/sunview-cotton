"""Validation metrics must stay honest when organs get small."""

import numpy as np
import pytest

from clb import validate


def test_identity_gives_perfect_scores():
    a = np.array([0.0, 1.0, 2.0, 3.0])
    m = validate.metrics(a, a)
    assert m["total_ratio"] == pytest.approx(1.0)
    assert m["wape"] == pytest.approx(0.0, abs=1e-9)
    assert m["median_rel"] == pytest.approx(0.0, abs=1e-9)


def test_scale_bias_is_reported_by_total_ratio():
    a = np.array([1.0, 2.0, 3.0, 4.0])
    m = validate.metrics(a, a * 1.1)
    assert m["total_ratio"] == pytest.approx(1.1, abs=2e-3)
    assert m["median_rel"] == pytest.approx(1 / 11, abs=2e-3)
    assert m["spearman"] == pytest.approx(1.0)
    assert m["wape"] == pytest.approx(1 / 11, abs=2e-3)


def test_min_area_drops_subpixel_organs_but_not_the_total():
    ours = np.array([0.001, 1.0, 2.0])
    ref = np.array([0.0, 1.0, 2.0])
    m = validate.metrics(ours, ref, min_area=0.01)
    assert m["n_organs"] == 2
    assert m["n_organs_all"] == 3
    assert m["wape"] > 0            # the dropped organ still counts in the total


def test_empty_input_is_reported_not_crashed():
    m = validate.metrics(np.zeros(3), np.zeros(3))
    assert m["n_organs"] == 0
    assert m["n_organs_all"] == 0
    assert m["n_zero_ref"] == 0 and m["n_zero_ours"] == 0 and m["n_zero_both"] == 0
