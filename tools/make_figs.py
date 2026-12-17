"""Build every figure in the paper from results/ (never hand-edited).

    python tools/make_figs.py

All geometry, type and colour come from `clb.plotstyle`, which implements the
spec in `docs/07-绘图规范.md` (lifted from the ICME paper already in this
workspace: 3.5 in single column, 8 pt labels, 7 pt ticks, grey/blue/red trio,
no in-figure title).  Each figure is written twice: `.pdf` for LaTeX and `.png`
for preview.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib.pyplot as plt
import numpy as np

from clb import plotstyle as ps

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figs"

# secondary series on the right axis: warm tint, dark ink for the numbers
BAR = "#E9CB8C"
BAR_INK = "#8A6B2A"


def load(name: str) -> dict:
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# F3: the flip -- band x sun elevation
# --------------------------------------------------------------------------- #
def fig_flip(e1: dict):
    base = e1["cases"][0]
    suns = base["suns"]
    bands = suns[0]["bands"]
    M = np.array([[b["frac"] for b in s["bands"]] for s in suns]).T * 100.0
    zl = [f"{b['z_lo']:.1f}–{b['z_hi']:.1f}" for b in bands]
    xl = [f"{s['elev']:.0f}$^\\circ$" for s in suns]

    fig, ax = plt.subplots(figsize=ps.figsize("single", "heat"))
    im = ps.heatmap(ax, M, xl, zl, vmin=0, vmax=70, fmt="{:.0f}")
    ax.set_xlabel("sun elevation")
    ax.set_ylabel("height band (m)")
    cb = ps.colorbar(fig, im, ax, "% of leaf area in the beam")
    cb.ax.tick_params(labelsize=6)
    return ps.save(fig, FIG / "fig_flip")


# --------------------------------------------------------------------------- #
# F4: season -- dose per leaf / per boll, with the low-sun share behind
# --------------------------------------------------------------------------- #
def fig_season(e2: dict):
    dates = ["2024-06-30", "2024-07-30", "2024-09-30"]
    rows = {r["date"]: r for r in e2["rows"] if r["case"] == "base"}
    x = np.arange(len(dates))
    leaf = [rows[d]["leaf_dose_per_m2"] for d in dates]
    boll = [rows[d]["boll_dose_per_m2"] for d in dates]
    low = [100 * rows[d]["low_sun_share"] for d in dates]

    fig, ax = plt.subplots(figsize=ps.figsize("single", "line"))
    ax2 = ax.twinx()

    bars = ax2.bar(x, low, width=0.42, color=BAR, lw=0, zorder=0,
                   label="sun $<30^\\circ$ (right axis)")
    for xi, v in zip(x, low):
        ax2.text(xi, v + 1.0, f"{v:.1f}", ha="center", va="bottom",
                 fontsize=6, color=BAR_INK)
    ax2.set_ylim(0, 48)
    ax2.set_ylabel("low-sun share (%)", color=BAR_INK)
    ax2.tick_params(axis="y", colors=BAR_INK, labelsize=7)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color(BAR_INK)

    ax.plot(x, leaf, "-o", color=ps.BLUE, label="per leaf", zorder=3)
    ax.plot(x, boll, "-s", color=ps.RED, label="per boll", zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels(["30 Jun", "30 Jul", "30 Sep"])
    ax.set_ylabel("daily exposure per unit area (h)")
    # headroom matters: the 30 June leaf dose (1.136) is the maximum of the series
    # data-driven headroom: a hard-coded limit clipped the 30 June leaf dose once
    ax.set_ylim(0, 1.15 * max(max(leaf), max(boll)))
    ax.set_xlim(-0.45, len(dates) - 0.55)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ps.strip(ax)
    ps.strip(ax2, left=False)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ps.top_legend(ax, handles=h1 + h2, labels=l1 + l2, ncol=1, y=1.02)
    return ps.save(fig, FIG / "fig_season")


# --------------------------------------------------------------------------- #
# F5: management -- canopy vs boll, colour = defoliation, marker = topping
# --------------------------------------------------------------------------- #
def fig_manage(e3: dict):
    rows = e3["rows"]
    fig, ax = plt.subplots(figsize=ps.figsize("single", "line"))
    for r in rows:
        ax.scatter(r["leaf_dose_per_m2"], r["boll_dose_per_m2"], s=16,
                   marker=ps.TOPPING_MARKER[r["topping_node"]],
                   color=ps.DEFOL_COLOR[r["defoliation"]],
                   edgecolor=ps.INK, linewidth=0.4, zorder=3)
    for r in rows:
        if r["case"] in ("d0_t15", "d60_t15"):
            ax.annotate(r["case"], (r["leaf_dose_per_m2"], r["boll_dose_per_m2"]),
                        textcoords="offset points", xytext=(4, 3), fontsize=6)
    ax.set_xlabel("exposure per unit leaf area (h)")
    ax.set_ylabel("exposure per unit boll area (h)")
    ps.strip(ax)
    ps.ygrid(ax)

    handles = [plt.Line2D([], [], marker="o", ls="", ms=3.5,
                          markerfacecolor=c, markeredgecolor=ps.INK, markeredgewidth=0.4,
                          label=f"defol {int(d * 100)}%")
               for d, c in ps.DEFOL_COLOR.items()]
    fig.legend(handles=handles, frameon=False, ncol=3, loc="lower center",
               bbox_to_anchor=(0.5, 0.94), handlelength=1.4)
    marker_handles = [plt.Line2D([], [], marker=ps.TOPPING_MARKER[n], ls="", ms=3.5,
                                 color=ps.INK, label=f"top {n}")
                      for n in sorted(ps.TOPPING_MARKER)]
    ax.legend(handles=marker_handles, frameon=False, ncol=3, loc="lower right",
              fontsize=6, handletextpad=0.2, columnspacing=0.8, borderpad=0.1,
              labelspacing=0.2, title="topping node", title_fontsize=6)
    return ps.save(fig, FIG / "fig_manage")


# --------------------------------------------------------------------------- #
# S: the style sheet itself (palette, type scale, line specimens)
# --------------------------------------------------------------------------- #
def fig_style():
    """The spec drawn as a figure: palette, type scale, strokes, axes."""
    fig = plt.figure(figsize=ps.figsize("double", 1.9))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.25, 0.95, 1.05, 0.85],
                          left=0.015, right=0.985, top=0.92, bottom=0.04, wspace=0.30)

    # (a) palette
    ax = fig.add_subplot(gs[0, 0])
    ax.set_xlim(0, 3.5); ax.set_ylim(0, 6.6); ax.axis("off")
    ax.text(0, 6.25, "a  palette", fontsize=9, color=ps.INK)
    for i, (name, col) in enumerate([("ink", ps.INK), ("grey", ps.GREY),
                                     ("blue", ps.BLUE), ("red", ps.RED),
                                     ("orange", ps.ORANGE), ("green", ps.GREEN)]):
        y = 5.35 - i * 0.92
        ax.add_patch(plt.Rectangle((0, y), 0.55, 0.55, color=col, lw=0))
        ax.text(0.68, y + 0.28, name, fontsize=7, va="center")
        ax.text(1.75, y + 0.28, col, fontsize=6, va="center", color="#555555")

    # (b) type scale
    ax = fig.add_subplot(gs[0, 1])
    ax.set_xlim(0, 1.6); ax.set_ylim(0, 6.6); ax.axis("off")
    ax.text(0, 6.25, "b  type", fontsize=9)
    for y, txt, size in [(5.0, "panel 9 pt", 9), (3.85, "label 8 pt", 8),
                         (2.85, "tick 7 pt", 7), (2.0, "note 6 pt", 6)]:
        ax.text(0, y, txt, fontsize=size, va="center")
    ax.text(0, 0.75, "DejaVu Sans, pdf.fonttype 42", fontsize=6,
            va="center", color="#555555")

    # (c) strokes
    ax = fig.add_subplot(gs[0, 2])
    ax.set_xlim(0, 4.6); ax.set_ylim(0, 6.6); ax.axis("off")
    ax.text(0, 6.25, "c  strokes", fontsize=9)
    xx = np.linspace(0.1, 3.3, 10)
    ax.plot(xx, np.full_like(xx, 5.1), "-", color=ps.BLUE, lw=1.0)
    ax.text(3.55, 5.1, "lw 1.0", fontsize=6, va="center")
    ax.plot(xx, np.full_like(xx, 4.15), "--", color=ps.GREY, lw=0.8)
    ax.text(3.55, 4.15, "lw 0.8", fontsize=6, va="center")
    for j, (m, c) in enumerate([("o", ps.RED), ("s", ps.BLUE), ("^", ps.ORANGE)]):
        ax.plot(xx[1:8:2], np.full(4, 3.15 - j * 0.85), m, color=c, ms=3,
                markeredgewidth=0.5)
    ax.text(3.55, 2.3, "ms 3", fontsize=6, va="center")

    # (d) axes + grid
    ax = fig.add_subplot(gs[0, 3])
    ax.plot([0, 1, 2, 3], [1.0, 2.4, 2.0, 3.1], "-o", color=ps.BLUE)
    ps.strip(ax); ps.ygrid(ax)
    ax.set_xlabel("label 8 pt", labelpad=2)
    ax.set_xticks([0, 1, 2, 3])
    ax.text(0.0, 1.16, "d  axes", transform=ax.transAxes, fontsize=9)

    return ps.save(fig, FIG / "fig_style")




# --------------------------------------------------------------------------- #
# F6: the PADA plane -- does the nine-name taxonomy constrain light?
# --------------------------------------------------------------------------- #
def fig_pada(e4: dict):
    """Scatter + marginal densities (real vs grid) on the left, ranges on the right."""
    rows = e4["rows"]
    ga = np.array([r["alpha"] for r in rows])
    gb = np.array([r["beta"] for r in rows])
    dose = np.array([r["boll_dose_per_m2"] for r in rows])


    scan_path = ROOT / "results" / "scans" / "pada.json"
    scans = json.loads(scan_path.read_text(encoding="utf-8"))["scans"] if scan_path.exists() else []
    ra = np.array([s["alpha"] for s in scans])
    rb = np.array([s["beta"] for s in scans])

    # drawn at the printed width (0.84 x text width) so the type is not shrunk
    fig = plt.figure(figsize=(6.0, 2.55))
    outer = fig.add_gridspec(1, 3, width_ratios=[1.08, 1.0, 0.05], wspace=0.50,
                             left=0.06, right=0.985, top=0.93, bottom=0.14)
    inner = outer[0].subgridspec(2, 2, height_ratios=[1, 0.26], width_ratios=[1, 0.26],
                                 hspace=0.07, wspace=0.07)
    ax = fig.add_subplot(inner[0, 0])
    axt = fig.add_subplot(inner[1, 0], sharex=ax)
    axr = fig.add_subplot(inner[0, 1], sharey=ax)
    fig.add_subplot(inner[1, 1]).axis("off")

    if len(ra):
        ax.scatter(ra, rb, s=6, c="#c2c2c2", alpha=0.8, linewidth=0, zorder=2)
    vmin, vmax = float(dose.min()), float(dose.max())
    sc = ax.scatter(ga, gb, c=dose, cmap=ps.SEQ, vmin=vmin, vmax=vmax, s=26,
                    edgecolor=ps.INK, linewidth=0.4, zorder=3)
    for v in (-5, 5):
        ax.axhline(v, color=ps.GREY, lw=0.6, ls="--")
        ax.axvline(v, color=ps.GREY, lw=0.6, ls="--")
    ax.axhline(0, color=ps.INK, lw=0.5, alpha=0.35)
    ax.axvline(0, color=ps.INK, lw=0.5, alpha=0.35)
    ax.set_ylabel("$\\beta$ (deg)")
    ps.strip(ax)

    bins_a = np.linspace(min(ga.min(), ra.min() if len(ra) else ga.min()) - 2,
                         max(ga.max(), ra.max() if len(ra) else ga.max()) + 2, 16)
    bins_b = np.linspace(min(gb.min(), rb.min() if len(rb) else gb.min()) - 2,
                         max(gb.max(), rb.max() if len(rb) else gb.max()) + 2, 14)
    if len(ra):
        axt.hist(ra, bins=bins_a, density=True, color=ps.GREY, alpha=0.45, lw=0)
        axr.hist(rb, bins=bins_b, density=True, color=ps.GREY, alpha=0.45, lw=0,
                 orientation="horizontal")
    axt.hist(ga, bins=bins_a, density=True, histtype="step", color=ps.INK, lw=0.9)
    axr.hist(gb, bins=bins_b, density=True, histtype="step", color=ps.INK, lw=0.9,
             orientation="horizontal")

    for a in (axt, axr):
        ps.strip(a)
        a.tick_params(labelleft=False, labelbottom=False, length=2)
    axt.set_xlabel("$\\alpha$ (deg)")
    axt.set_yticks([])

    # right panel: within-region ranges
    ax2 = fig.add_subplot(outer[1])
    stats = {}
    for r in rows:
        stats.setdefault(r["region"], []).append(r["boll_dose_per_m2"])
    items = [(k, min(v), max(v), sum(v) / len(v), len(v))
             for k, v in stats.items()]
    items.sort(key=lambda t: t[3])
    for i, (name, lo, hi, mu, n) in enumerate(items):
        ax2.plot([lo, hi], [i, i], color=ps.GREY, lw=1.2, zorder=2)
        ax2.scatter([mu], [i], color=ps.BLUE, s=18, zorder=3,
                    edgecolor=ps.INK, linewidth=0.4)
        ax2.text(hi + 0.008, i, f"n={n}", va="center", fontsize=6, color="#555555")
    ax2.set_yticks(range(len(items)))
    ax2.set_yticklabels([t[0].replace("_", " ") for t in items], fontsize=7)
    ax2.yaxis.tick_left()
    ax2.set_xlabel("boll exposure per unit area (h)")
    ax2.set_xlim(min(t[1] for t in items) - 0.02, max(t[2] for t in items) + 0.10)
    ps.strip(ax2)
    ps.ygrid(ax2)

    # Vertical colour bar at the right edge, matching Fig. 1 and Fig. 3.
    from matplotlib.ticker import FormatStrFormatter
    cax = fig.add_subplot(outer[2])
    cb = fig.colorbar(sc, cax=cax, orientation="vertical",
                      ticks=[vmin, (vmin + vmax) / 2, vmax])
    cb.ax.yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    cb.ax.tick_params(labelsize=6, length=1.5, width=0.4, pad=1)
    cb.outline.set_linewidth(0.4)
    cb.set_label("boll exposure per unit area (h)", fontsize=6, labelpad=2)
    return ps.save(fig, FIG / "fig_pada")




# --------------------------------------------------------------------------- #
# review-5: boll-class daily-integral validation (working point vs reference)
# --------------------------------------------------------------------------- #
def fig_daily(paired: dict):
    err = paired["per_boll_error"]
    fig, axes = plt.subplots(1, 2, figsize=ps.figsize("single", "line"),
                             gridspec_kw={"wspace": 0.48})
    x = np.arange(2)
    width = 0.34
    labels = ["intact", "60%\ndefoliated"]
    panels = [
        ("(a) Boll WAPE", "boll WAPE (%)",
         [100 * err["working_wape_intact"], 100 * err["working_wape_defoliated"]],
         [100 * err["reference_convergence_wape_intact"],
          100 * err["reference_convergence_wape_defoliated"]], "{:.2f}"),
        ("(b) Boll P95 relative error", "P95 relative error (%)",
         [100 * err["working_p95_rel_intact"], 100 * err["working_p95_rel_defoliated"]],
         [100 * err["reference_convergence_p95_intact"],
          100 * err["reference_convergence_p95_defoliated"]], "{:.1f}"),
    ]
    for ax, (title, ylabel, work, reference, fmt) in zip(axes, panels):
        ax.bar(x - width / 2, work, width, color=ps.BLUE,
               label="288 vs 1024 px")
        ax.bar(x + width / 2, reference, width, color=ps.GREY, alpha=0.55,
               hatch="///", edgecolor="white", label="1024 vs 2048 px")
        for offset, values in ((-width / 2, work), (width / 2, reference)):
            for xi, value in zip(x + offset, values):
                ax.text(xi, value, fmt.format(value), ha="center", va="bottom",
                        fontsize=5)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=6)
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, max(work + reference) * 1.28)
        ax.set_title(title, fontsize=7)
        ps.strip(ax)
        ps.ygrid(ax)
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=ps.BLUE, label="288 vs 1024 px"),
               Patch(facecolor=ps.GREY, alpha=0.55, hatch="///", edgecolor="white",
                     label="1024 vs 2048 px")]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.02),
               ncol=2, frameon=False, fontsize=5.5)
    fig.subplots_adjust(left=0.16, right=0.98, bottom=0.2, top=0.78)
    return ps.save(fig, FIG / "fig_daily")


# --------------------------------------------------------------------------- #
# F8: where the diffuse sky lands (E7)
# --------------------------------------------------------------------------- #
def fig_sky(e7: dict):
    case = e7["cases"][0]
    beam = case["beam_bands"]
    total = case["total_bands"]
    z = [f"{b['z_lo']:.1f}–{b['z_hi']:.1f}" for b in beam]
    y = np.arange(len(beam))
    fig, ax = plt.subplots(figsize=ps.figsize("single", "line"))
    ax.barh(y + 0.18, [b["dose_per_m2"] for b in beam], height=0.34,
            color=ps.GREY, label="beam only")
    ax.barh(y - 0.18, [b["dose_per_m2"] for b in total], height=0.34,
            color=ps.BLUE, label="beam + sky")
    ax.set_yticks(y)
    ax.set_yticklabels(z, fontsize=6)
    ax.set_xlabel("leaf exposure per unit area (h)")
    ax.set_ylabel("height band (m)")
    ps.strip(ax)
    ps.ygrid(ax)
    ps.top_legend(ax, ncol=2, y=1.02)
    return ps.save(fig, FIG / "fig_sky")


def fig_sampling_budget(budget: dict):
    """Supplementary Fig.: top-21 selection quality vs N sampled directions."""
    labels = ["N1", "N2", "N3", "N5", "N7", "N9", "N11", "N15", "N21", "N31", "full"]
    tick_labels = ["1", "2", "3", "5", "7", "9", "11", "15", "21", "31", "full"]
    colors = {"2024-07-30": ps.BLUE, "2024-09-30": ps.RED}
    fig, axes = plt.subplots(1, 2, figsize=ps.figsize("double", "wide"),
                             gridspec_kw={"wspace": 0.28})
    for date, item in budget["dates"].items():
        xs, hits, coverage = [], [], []
        for i, label in enumerate(labels):
            cand = item["candidates"].get(label)
            if cand is None:
                continue
            xs.append(i)
            ev = cand["evaluations"]["1024"]
            hits.append(ev["hits"])
            coverage.append(100.0 * ev["coverage"])
        axes[0].plot(xs, hits, marker="o", ms=3.2, lw=0.9,
                     color=colors.get(date, ps.GREY), label=date)
        axes[1].plot(xs, coverage, marker="o", ms=3.2, lw=0.9,
                     color=colors.get(date, ps.GREY), label=date)
    for ax, ylabel, title in (
        (axes[0], "hits among reference top 21", "(a) Hits"),
        (axes[1], "coverage of reference positive gain (%)", "(b) Coverage"),
    ):
        ax.set_xticks(np.arange(len(labels)))
        ax.set_xticklabels(tick_labels, fontsize=6)
        ax.set_xlabel("number of sampled directions N")
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontsize=7)
        ps.strip(ax)
        ps.ygrid(ax)
    axes[0].set_ylim(0, 22)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.00),
               ncol=2, frameon=False, fontsize=6)
    fig.subplots_adjust(top=0.80, bottom=0.22)
    return ps.save(fig, FIG / "fig_sampling_budget")


def fig_example_boll(example: dict):
    """Supplementary Fig.: the missed boll's per-direction area/gain profile."""
    b = example["boll"]
    hours = np.asarray(b["hours"], float)
    dA = np.asarray(b["deltaA_1024_m2"], float)
    dD = np.asarray(b["deltaD_1024_m2h"], float)
    fig, axes = plt.subplots(1, 2, figsize=ps.figsize("double", "line"),
                             gridspec_kw={"wspace": 0.32})
    for ax in axes:
        ax.plot(hours, dA if ax is axes[0] else dD, color=ps.BLUE, lw=1.0)
        ax.axvline(example["noon_hour"], color=ps.GREY, ls=":", lw=0.8)
        third_hour = hours[len(hours) // 3 - 1]
        ax.axvspan(hours[0], third_hour, color=ps.GREY, alpha=0.10, lw=0)
        ax.set_xlabel("local hour (UTC+8)")
        ps.strip(ax)
        ps.ygrid(ax)
    axes[0].set_ylabel("visible-area difference $\\Delta A$ (m$^2$)")
    axes[1].set_ylabel("weighted difference $\\Delta D$ (m$^2\\cdot$h)")
    axes[0].set_title("(a) Visible-area difference", fontsize=7)
    axes[1].set_title("(b) Weighted contribution", fontsize=7)
    axes[0].text(0.02, 0.96,
                 f"boll {b['boll_index']} · plant {b['plant']} · z = {b['z_m']:.2f} m",
                 transform=axes[0].transAxes, va="top", ha="left", fontsize=5.5)
    axes[1].annotate(f"peak {b['peak_hour_1024']:.2f} h",
                     xy=(b["peak_hour_1024"], dD.max()),
                     xytext=(4, 4), textcoords="offset points", fontsize=5.5)
    fig.subplots_adjust(top=0.86, bottom=0.22)
    return ps.save(fig, FIG / "fig_example_boll")


def main() -> int:
    ps.apply()
    e1, e2, e3 = load("e1/e1.json"), load("e2/e2.json"), load("e3/e3.json")
    figs = [fig_flip(e1), fig_season(e2), fig_manage(e3)]
    if (ROOT / "results" / "e4" / "e4.json").exists():
        figs.append(fig_pada(load("e4/e4.json")))
    if (ROOT / "results" / "e7" / "e7.json").exists():
        figs.append(fig_sky(load("e7/e7.json")))
    if (ROOT / "results" / "paired" / "paired.json").exists():
        figs.append(fig_daily(load("paired/paired.json")))
    if (ROOT / "results" / "snapshot" / "sampling_budget.json").exists():
        figs.append(fig_sampling_budget(load("snapshot/sampling_budget.json")))
    if (ROOT / "results" / "snapshot" / "example_boll.json").exists():
        figs.append(fig_example_boll(load("snapshot/example_boll.json")))
    figs.append(fig_style())
    for paths in figs:
        print("wrote", ", ".join(p.name for p in paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
