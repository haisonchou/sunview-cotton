"""Print the paired-defoliation table from the per-boll result JSON.

This is the public one-command bridge from the per-boll daily output
(``results/daily/daily.json`` -> ``results/paired/paired.json``) to the table
values used in the paper.  It writes CSV and a LaTeX snippet.

    python tools/make_paired_table.py
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paired", default=str(ROOT / "results" / "paired" / "paired.json"))
    ap.add_argument("--out-csv", default=str(ROOT / "results" / "paired" / "table3.csv"))
    ap.add_argument("--out-tex", default=str(ROOT / "results" / "paired" / "table3.tex"))
    args = ap.parse_args()

    d = json.loads(Path(args.paired).read_text(encoding="utf-8"))
    a = d["absolute_gain"]
    r = d["relative_gain"]
    e = d["per_boll_error"]
    c = d["concentration"]
    rows = [
        ("Canopy total (m2*h)",
         f"{d['canopy_total_m2h']['intact']:.3f} -> {d['canopy_total_m2h']['defoliated']:.3f} "
         f"({100*d['canopy_total_m2h']['change_rel']:+.1f}%)"),
        ("Exposure per unit boll area (h)",
         f"{d['boll_dose_per_area_h']['intact']:.4f} -> {d['boll_dose_per_area_h']['defoliated']:.4f} "
         f"({100*d['boll_dose_per_area_h']['change_rel']:+.1f}%)"),
        ("Paired absolute gain, median [P25, P75] (h)",
         f"{a['median_per_area_h']:.4f} [{a['p25_per_area_h']:.4f}, {a['p75_per_area_h']:.4f}]"),
        ("Paired relative gain, median [P25, P75]",
         f"{100*r['median']:+.1f}% [{100*r['p25']:+.1f}%, {100*r['p75']:+.1f}%]"),
        ("288 px positive bolls",
         f"{e['raster_positive_n']}/{d['n_bolls']}"),
        ("Resolved positive bolls (both references)",
         f"{e['resolved_positive_n_all']}/{d['n_bolls']} "
         f"({100*e['resolved_positive_fraction_all']:.1f}%)"),
        ("Top-decile positive-gain share",
         f"{100*c['top_decile_share']:.1f}% "
         f"({100*c['top_decile_share_1024']:.1f}% / {100*c['top_decile_share_2048']:.1f}% "
         f"at 1024 / 2048 px)"),
        ("Zero-baseline bolls", str(d["n_zero_baseline_bolls"])),
    ]
    csv_path = Path(args.out_csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["quantity", "value"])
        w.writerows(rows)
    lines = [r"\begin{tabular}{@{}l l@{}}", r"\toprule",
             r"quantity & value \\", r"\midrule"]
    for k, v in rows:
        lines.append(f"{k} & {v} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    Path(args.out_tex).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("wrote", csv_path)
    print("wrote", args.out_tex)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
