"""E5: run the Cycles cross-check (issue #2) end to end.

For every (canopy, sun) pair:

1. export the same geometry the rasteriser sees (`clb.scene.export_case`);
2. render an object-ID image from the sun with Cycles (`blender/render_id.py`);
3. decode it to per-organ projected areas (`clb.validate.organ_areas`);
4. compare with `clb.budget.beam_area` at the same framing.

Writes `results/e5/e5.json`; `rows` feed `tools/build_numbers.py`.

    python tools/run_e5_validate.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from clb import budget, config, experiments, scene, validate

ROOT = Path(__file__).resolve().parents[1]
BLENDER = (os.environ.get("BLENDER") or shutil.which("blender")
           or r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
CFG = ROOT / "configs" / "e5_validate.yaml"
OUT = ROOT / "results" / "e5" / "e5.json"
WORK = ROOT / "out" / "e5"


def render_id(scene_dir: Path, out_dir: Path, sun: float, az: float, res: int, extent: float) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [BLENDER, "-b", "-P", str(ROOT / "blender" / "render_id.py"), "--",
           "--scene", str(scene_dir), "--out", str(out_dir),
           "--sun", str(sun), "--azimuth", str(az),
           "--res", str(res), "--extent", str(extent)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tag = f"id_s{sun:04.1f}_a{az:05.1f}"
    return out_dir / f"{tag}.png"


def main() -> int:
    cfg = config.load_experiment(CFG)
    res = int(cfg["beam"]["res"])
    extent = float(cfg["beam"]["extent_m"])
    suns = [float(x) for x in cfg["extra"]["suns"]]
    az = float(cfg["extra"]["az"])
    date = str(cfg["extra"].get("date", "2024-06-30"))
    min_area = 4.0 * (extent / res) ** 2

    rows = []
    detail = []
    for case in cfg["cases"]:
        scene_dir = WORK / "scene" / case["id"]
        scene.export_case(case["params"], cfg["tt"], scene_dir, site=cfg["site"],
                          date=date, poses=False)
        sample = budget.build_sample(case["params"], cfg["tt"])
        per_sun = []
        for sun in suns:
            png = render_id(scene_dir, WORK / "id" / case["id"], sun, az, res, extent)
            ref = validate.organ_areas(png, extent, len(sample.organs))
            ours = budget.beam_area(sample, sun, az, res=res, extent_m=extent)
            m = validate.metrics(ours, ref, min_area=min_area)
            row = {"case": case["id"], "sun": sun, **m}
            rows.append(row)
            per_sun.append({"sun": sun, "metrics": m})
            print(f"{case['id']:10s} sun={sun:>4.0f}  ratio={m['total_ratio']:.3f}  "
                  f"median={m['median_rel']:.3f}  p95={m['p95_rel']:.3f}  "
                  f"rho={m['spearman']:.3f}  wape={m['wape']:.3f}")
        detail.append({"case": case["id"], "suns": per_sun})

    payload = {
        "schema": 1,
        "experiment": "e5",
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git": experiments.git_hash(),
        "config": str(CFG.relative_to(ROOT)).replace("\\", "/"),
        "reference": "Cycles 1 spp, ortho, object-ID image (blender/render_id.py)",
        "beam": {"res": res, "extent_m": extent, "min_area_m2": min_area},
        "metrics": {
            "min_area_rule": "max(ours,ref) >= 4 px at this resolution",
            "relative_error": "abs(ref-ours)/max(ref,ours,1e-12)",
            "wape": "sum(abs(ref-ours))/sum(ref)",
            "quantile_scope": "organs with max(ours,ref) >= 4 px",
        },
        "date": date, "az": az,
        "rows": rows,
        "summary": {
            "n_pairs": len(rows),
            "ratio_min": round(min(r["total_ratio"] for r in rows), 4),
            "ratio_max": round(max(r["total_ratio"] for r in rows), 4),
            "wape_max": round(max(r["wape"] for r in rows), 4),
            "median_max": round(max(r["median_rel"] for r in rows), 4),
            "p95_max": round(max(r["p95_rel"] for r in rows), 4),
            "spearman_min": round(min(r["spearman"] for r in rows), 4),
        },
        "cases": detail,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"-> {OUT.relative_to(ROOT)}  ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
