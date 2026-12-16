"""The figure spec must fail loudly if someone edits the style by accident."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest
from matplotlib import colors as mcolors

from clb import plotstyle as ps


def test_apply_installs_the_icme_numbers():
    ps.apply()
    # IEEE practice: body text is serif (Times), figure text is sans-serif with
    # Helvetica metrics; DejaVu is only the last-resort fallback.
    assert plt.rcParams["font.family"][0] == "sans-serif"
    assert plt.rcParams["font.sans-serif"][0] == "Arial"
    assert plt.rcParams["font.sans-serif"][-1] == "DejaVu Sans"
    assert plt.rcParams["font.size"] == 8
    assert plt.rcParams["axes.labelsize"] == 8
    assert plt.rcParams["axes.titlesize"] == 9
    assert plt.rcParams["legend.fontsize"] == 7
    assert plt.rcParams["xtick.labelsize"] == 7
    assert plt.rcParams["pdf.fonttype"] == 42
    assert plt.rcParams["savefig.bbox"] == "tight"
    assert plt.rcParams["grid.linewidth"] == 0.3
    assert plt.rcParams["legend.frameon"] is False


def test_figsize_matches_the_spec():
    assert ps.figsize("single", "line") == (3.5, 2.1)
    assert ps.figsize("single", "bar") == (3.5, 2.0)
    assert ps.figsize("double", "line")[0] == 7.16
    assert ps.figsize("single", 2.5) == (3.5, 2.5)


def test_palette_is_hex_and_complete():
    for color in (ps.INK, ps.GREY, ps.BLUE, ps.RED, ps.ORANGE, ps.GREEN):
        assert mcolors.is_color_like(color)
        assert len(color) == 7 and color.startswith("#")
    assert ps.DEFOL_COLOR[0.0] == ps.BLUE
    assert set(ps.TOPPING_MARKER) == {12, 15, 18}


def test_save_writes_a_pdf_and_a_png(tmp_path):
    ps.apply()
    fig, ax = plt.subplots(figsize=(2, 1))
    ax.plot([0, 1], [0, 1])
    pdf, png = ps.save(fig, tmp_path / "fig_test")
    assert pdf.exists() and pdf.suffix == ".pdf"
    assert png.exists() and png.suffix == ".png"


def test_heatmap_annotates_and_flips_origin():
    ps.apply()
    fig, ax = plt.subplots()
    M = [[1.0, 2.0], [3.0, 4.0]]
    im = ps.heatmap(ax, M, ["a", "b"], ["low", "high"], vmax=4)
    assert len(ax.texts) == 4
    assert ax.get_ylim()[0] == pytest.approx(-0.5)   # origin lower
    assert im.get_clim() == (0.0, 4.0)
