"""Config loading and validation.

Every experiment is a small YAML file; nothing is hard-coded in the runner.  A
typo in a canopy parameter must fail loudly (reviewers cannot see our typos, but
a silent default can change a published number).
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import yaml

from . import geometry, solar

DEFAULT_BEAM = {"res": 256, "extent_m": 1.6}
DEFAULT_CANOPY = {
    "tt": 1250.0,
    "density": 18.0,
    "topping_node": 15,
    "defoliation": 0.0,
    "seed": 0,
    "n_rows": 2,
    "n_per_row": 7,
}


def load_yaml(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def site_from(cfg: dict) -> solar.Site:
    return solar.Site(
        name=str(cfg.get("name", "site")),
        lat=float(cfg["lat"]),
        lon=float(cfg["lon"]),
        tz=float(cfg["tz"]),
        row_bearing_deg=float(cfg.get("row_bearing_deg", 90.0)),
    )


def param_dict(cfg: dict) -> dict:
    """Validate a (possibly partial) canopy-parameter mapping against Params."""
    known = {f.name for f in dataclasses.fields(geometry.Params)}
    unknown = set(cfg) - known
    if unknown:
        raise KeyError(f"unknown canopy parameter(s): {sorted(unknown)}; "
                       f"known: {sorted(known)}")
    return dict(cfg)


def params_from(cfg: dict) -> geometry.Params:
    """Build Params from a *complete* mapping (unknown keys rejected)."""
    return geometry.Params(**param_dict(cfg))


def load_experiment(path: str | Path) -> dict:
    """Read an experiment file and return a normalised dict.

    Shape:
        site:   solar.Site
        base:   geometry.Params
        cases:  [{id, params, ...}]   (params = base overridden per case)
        beam:   {res, extent_m}
        extra:  whatever else the experiment needs (suns, dates, grid, ...)
    """
    raw = load_yaml(path)
    root = Path(path).parent

    site_cfg = raw.get("site")
    if isinstance(site_cfg, str):
        site_cfg = load_yaml(root / site_cfg)
    if not site_cfg:
        raise KeyError(f"{path}: missing 'site'")
    site = site_from(site_cfg)

    canopy_cfg = dict(DEFAULT_CANOPY)
    canopy_cfg.update(raw.get("canopy") or {})
    tt = float(canopy_cfg.pop("tt", DEFAULT_CANOPY["tt"]))
    base = params_from(canopy_cfg)

    beam = dict(DEFAULT_BEAM)
    beam.update(raw.get("beam") or {})

    cases = []
    for i, item in enumerate(raw.get("cases") or [{"id": "base"}]):
        over = {k: v for k, v in item.items() if k not in ("id", "note")}
        params = dataclasses.replace(base, **param_dict(over)) if over else base
        cases.append({"id": item.get("id", f"case{i}"), "params": params,
                      "note": item.get("note", "")})

    extra = {k: v for k, v in raw.items()
             if k not in ("site", "canopy", "cases", "beam")}
    return {"site": site, "base": base, "cases": cases, "beam": beam,
            "tt": tt, "extra": extra, "source": str(path)}
