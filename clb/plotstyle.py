"""One figure style for every figure in the paper.

The specification is lifted from the ICME submission already in this workspace
(`ICME/scripts/make_figures.py`), which draws at 3.5 x 2.1 in with 8 pt labels,
7 pt ticks, `pdf.fonttype 42`, a grey/blue/red trio and no in-figure title.  We
keep those numbers and extend the palette only where a figure needs a third
treatment level -- see `docs/07-绘图规范.md` for the rationale and the checklist.

Usage
-----
    from clb import plotstyle as ps
    ps.apply()
    fig, ax = plt.subplots(figsize=ps.figsize("single", 2.1))
    ...
    ps.save(fig, "docs/figs/fig_x")        # writes fig_x.pdf + fig_x.png

Rules that are not expressible in rcParams live in the helpers: `strip` (spines),
`top_legend` (legend above the axes, as in the ICME figure), `heatmap` (annotated
cells, fixed colorbar) and `save` (always a vector PDF plus a 300 dpi PNG).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import colors as mcolors

# --------------------------------------------------------------------------- #
# geometry (inches) -- single column = 3.5 in drawn, printed at 0.95\linewidth
# --------------------------------------------------------------------------- #
SINGLE_W = 3.5
DOUBLE_W = 7.16
HEIGHTS = {"line": 2.1, "bar": 2.0, "heat": 2.4, "compact": 1.9, "wide": 2.6}

# --------------------------------------------------------------------------- #
# palette
# --------------------------------------------------------------------------- #
INK = "#222222"        # text, spines
GREY = "#9aa0a6"       # context / control / aggregate  (from the ICME paper)
BLUE = "#1f77b4"       # primary series                   (from the ICME paper)
RED = "#d62728"        # the series that costs you         (from the ICME paper)
ORANGE = "#ff7f0e"     # third ordered level
GREEN = "#2ca02c"      # positive / vegetation

CAT = [BLUE, RED, ORANGE, GREEN]
DEFOL_COLOR = {0.0: BLUE, 0.3: ORANGE, 0.6: RED}
TOPPING_MARKER = {12: "v", 15: "o", 18: "^"}

SEQ = "inferno"        # dose / fraction maps: thermal-camera look, perceptually ordered
DIV = "RdBu_r"         # signed change, always centred at 0

# --------------------------------------------------------------------------- #
# rcParams
# --------------------------------------------------------------------------- #
RC = {
    # IEEE graphics guidance: sans-serif inside figures (body stays Times).
    # Arial first (Helvetica metrics, what IEEE reviewers expect), DejaVu last.
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 9,          # only for panel letters, never a sentence title
    "legend.fontsize": 7,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "axes.linewidth": 0.6,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "lines.linewidth": 1.0,
    "lines.markersize": 3.0,
    "lines.markeredgewidth": 0.5,
    "patch.linewidth": 0.5,
    "grid.linewidth": 0.3,
    "grid.alpha": 0.4,
    "legend.frameon": False,
    "legend.handlelength": 1.6,
    "legend.handletextpad": 0.4,
    "legend.columnspacing": 1.0,
    "figure.dpi": 200,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.unicode_minus": False,
}


def apply() -> None:
    """Install the spec.  Call once per figure script, before creating figures."""
    plt.rcParams.update(RC)


def figsize(width: str = "single", height: str | float = "line"):
    """(w, h) in inches; `width` is "single"/"double", `height` a key or a number."""
    w = {"single": SINGLE_W, "double": DOUBLE_W}[width]
    h = HEIGHTS[height] if isinstance(height, str) else float(height)
    return (w, h)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def strip(ax, left: bool = True, bottom: bool = True) -> None:
    """Drop the top/right spines -- the ICME figures have no box."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)


def top_legend(ax, ncol: int = 3, y: float = 1.02, **kw):
    """Legend above the axes, as in ICME fig_main (frameon=False)."""
    return ax.legend(frameon=False, ncol=ncol, loc="lower left",
                     bbox_to_anchor=(0.0, y), **kw)


def ygrid(ax) -> None:
    ax.grid(axis="y", lw=0.3, alpha=0.4)
    ax.set_axisbelow(True)


def heatmap(ax, M, xlabels, ylabels, *, vmin=0.0, vmax=None, cmap=SEQ,
            annotate=True, fmt="{:.0f}", annotate_threshold=0.55):
    """Annotated heatmap: origin lower, no aspect distortion, fixed limits.

    `annotate_threshold` chooses black or white text by the normalised value, so
    numbers stay readable on both ends of the colormap.
    """
    M = np.asarray(M, dtype=float)
    vmax = float(M.max()) if vmax is None else vmax
    im = ax.imshow(M, cmap=cmap, origin="lower", aspect="auto",
                   vmin=vmin, vmax=vmax,
                   extent=[-0.5, len(xlabels) - 0.5, -0.5, len(ylabels) - 0.5])
    ax.set_xticks(range(len(xlabels)))
    ax.set_xticklabels(xlabels)
    ax.set_yticks(range(len(ylabels)))
    ax.set_yticklabels(ylabels)
    if annotate:
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                v = M[i, j]
                dark = (v - vmin) / max(vmax - vmin, 1e-9)
                ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=6,
                        color="w" if dark < annotate_threshold else "k")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    return im


def colorbar(fig, im, ax, label: str = ""):
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
    cb.ax.tick_params(labelsize=6, width=0.4, length=2)
    cb.outline.set_linewidth(0.4)
    if label:
        cb.set_label(label, fontsize=7)
    return cb


def save(fig, stem: str | Path, png_dpi: int = 300) -> list[Path]:
    """Write `<stem>.pdf` (vector, for LaTeX) and `<stem>.png` (preview, for docs)."""
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    out = []
    fig.savefig(stem.with_suffix(".pdf"))
    fig.savefig(stem.with_suffix(".png"), dpi=png_dpi)
    out = [stem.with_suffix(".pdf"), stem.with_suffix(".png")]
    plt.close(fig)
    return out


def swatch(ax, x, y, color, label, width=0.8, height=0.5):
    """A palette chip for the style gallery figure."""
    ax.add_patch(plt.Rectangle((x, y), width, height, color=color, lw=0))
    ax.text(x + width + 0.08, y + height / 2, label, va="center", fontsize=7)
