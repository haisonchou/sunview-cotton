"""Command line: python -m clb {e1,e2,e3,export,sunpath,selftest}."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import budget, config, experiments, geometry, scene, solar


def _load(path: str) -> dict:
    return config.load_experiment(path)


def cmd_experiment(name: str, args) -> int:
    cfg = _load(args.config)
    runner = {"e1": experiments.run_e1, "e2": experiments.run_e2,
              "e3": experiments.run_e3}[name]
    if args.limit:
        cfg["cases"] = cfg["cases"][: args.limit]
    res = runner(cfg)
    path = experiments.write_result(args.out, res)
    for row in res["rows"]:
        print("  ".join(f"{k}={v}" for k, v in row.items()))
    print(f"-> {path}  ({len(res['rows'])} rows, git {res['git']})")
    return 0


def cmd_export(args) -> int:
    cfg = _load(args.config)
    case = next((c for c in cfg["cases"] if c["id"] == args.case), None)
    if case is None:
        print(f"no case {args.case!r}; have {[c['id'] for c in cfg['cases']]}", file=sys.stderr)
        return 2
    out = scene.export_case(case["params"], cfg["tt"], args.out, site=cfg["site"],
                            date=args.date, with_dose=args.dose, beam=cfg["beam"])
    print(f"-> {out}")
    return 0


def cmd_sunpath(args) -> int:
    cfg = _load(args.config)
    site = cfg["site"]
    noon, elev = solar.solar_noon(args.date, site)
    path = solar.sun_path(args.date, site, step_min=args.step)
    print(f"{site.name} {args.date}  solar noon {noon:5.2f} h local, "
          f"elev {elev:5.1f} deg, {len(path)} samples, "
          f"daylight {sum(s.weight_h for s in path):.2f} h")
    print(" hour   elev    az   weight")
    for s in path[:: args.every]:
        print(f"{s.hour:6.2f} {s.elev:6.2f} {s.az:6.1f} {s.weight_h:6.2f}")
    return 0


def cmd_selftest(args) -> int:
    site = solar.Site("changji", 44.2, 87.3, 8.0)
    fails = []

    def check(name, got, want, tol):
        ok = abs(got - want) <= tol
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: got {got:.2f}, want {want:.2f} +-{tol}")
        if not ok:
            fails.append(name)

    noon, elev = solar.solar_noon("2024-06-30", site)
    check("solar noon hour", noon, 14.24, 0.05)
    check("solar noon elevation 2024-06-30", elev, 68.97, 0.2)
    # Regression pins from this implementation (NOAA approximation).  The pilot
    # quoted 50.2 / 29.0 for the same wall-clock times; that used a slightly
    # different solar-time convention, so absolute agreement is 1-2 deg, not 0.1.
    for h, want in ((16.83, 51.90), (19.02, 28.70)):
        e, _ = solar.solar_position(solar.day_of_year("2024-06-30"), h,
                                    site.lat, site.lon, site.tz)
        check(f"elev at {h:.2f} h", e, want, 0.2)

    p = geometry.Params(topping_node=15, seed=0)
    s = budget.build_sample(p, 1250.0)
    print(f"[info] organs={len(s.organs)} tris={len(s.tris)} lai={s.lai:.2f} "
          f"height={s.height:.2f} m")
    if not (1.0 < s.lai < 20.0):
        fails.append("lai out of range")
    if not (0.3 < s.height < 2.0):
        fails.append("height out of range")

    path = [solar.Sun(h, e, site.relative_azimuth(az), 1.0)
            for h, e, az in ((12.0, 69.0, 180.0), (15.0, 45.0, 240.0), (18.0, 15.0, 280.0))]
    m = budget.dose(s, path, res=128, extent_m=1.6)
    print(f"[info] leaf_dose_per_m2={m['leaf_dose_per_m2']:.4f} "
          f"boll_dose_per_m2={m['boll_dose_per_m2']:.4f} "
          f"low_sun_share={m['low_sun_share']:.3f}")
    if not (m["leaf_dose_per_m2"] > 0 and m["boll_dose_per_m2"] > 0):
        fails.append("non-positive dose")

    print("SELFTEST", "PASS" if not fails else f"FAIL {fails}")
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="clb", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    for name in ("e1", "e2", "e3"):
        p = sub.add_parser(name)
        p.add_argument("--config", required=True)
        p.add_argument("--out", required=True)
        p.add_argument("--limit", type=int, default=0,
                       help="only the first N cases (smoke runs)")
        p.set_defaults(func=lambda a, n=name: cmd_experiment(n, a))

    p = sub.add_parser("export")
    p.add_argument("--config", required=True)
    p.add_argument("--case", default="base")
    p.add_argument("--date", default=None)
    p.add_argument("--dose", action="store_true")
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("sunpath")
    p.add_argument("--config", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--step", type=float, default=15.0)
    p.add_argument("--every", type=int, default=4)
    p.set_defaults(func=cmd_sunpath)

    p = sub.add_parser("selftest")
    p.set_defaults(func=cmd_selftest)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
