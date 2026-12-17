"""Write the reproducible 288-px snapshot-vs-full-day table.

Both dates use the same 288-px candidate rasters.  The top-21 selection is
scored against the full-day 1024- and 2048-px references; each scheme reports
only hits and coverage, plus the actual difference between the two references.

    python tools/make_snapshot_table.py
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "snapshot" / "snapshot.json"
OUT_CSV = ROOT / "results" / "snapshot" / "snapshot_table.csv"
OUT_TEX = ROOT / "results" / "snapshot" / "snapshot_table.tex"

METHODS = [
    ("full_day_288", "Full-day 288 px"),
    ("noon_288", "Noon 288 px"),
    ("three_frame_288", "Three-frame 288 px"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--csv", default=str(OUT_CSV))
    ap.add_argument("--tex", default=str(OUT_TEX))
    args = ap.parse_args()
    d = json.loads(Path(args.src).read_text(encoding="utf-8"))
    rows = []
    for date, item in d["dates"].items():
        for method, label in METHODS:
            a = item["evaluations"]["ref1024"][method]
            b = item["evaluations"]["ref2048"][method]
            dh = b["hits"] - a["hits"]
            dc = 100 * (b["coverage"] - a["coverage"])
            rows.append([
                date, label,
                f"{a['hits']}/{d['top_k']}", f"{100*a['coverage']:.1f}",
                f"{b['hits']}/{d['top_k']}", f"{100*b['coverage']:.1f}",
                "0" if dh == 0 else f"{dh:+d}",
                "0.00" if abs(dc) < 0.005 else f"{dc:+.2f}",
            ])
    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "method", "hits_1024", "coverage_1024_pct",
                    "hits_2048", "coverage_2048_pct",
                    "delta_hits_2048_minus_1024", "delta_coverage_pp"])
        w.writerows(rows)
    lines = [
        r"\begin{tabular}{@{}llrrrrrr@{}}",
        r"\toprule",
        r"date & scheme & hits@1024 & cov@1024 (\%) & hits@2048 & cov@2048 (\%) "
        r"& $\Delta$hits & $\Delta$cov (pp) \\",
        r"\midrule",
    ]
    for r in rows:
        lines.append(
            f"{r[0]} & {r[1]} & {r[2]} & {r[3]} & {r[4]} & {r[5]} & {r[6]} & {r[7]} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    tex_path = Path(args.tex)
    tex_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("wrote", csv_path)
    print("wrote", tex_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
