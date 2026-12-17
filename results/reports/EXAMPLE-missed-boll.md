# Experiment report — Single-boll missed example

*Paper:* Fig. S7, §4.4.  
*Data:* [`results/snapshot/example_boll.json`](../snapshot/example_boll.json),
[`results/daily/daily.json`](../daily/daily.json),
[`results/paired/paired.json`](../paired/paired.json).

> The JSON file is authoritative; this report summarizes it.

## Purpose

Why does a noon snapshot miss a boll that belongs to the full-day top 21? The
example is selected by a fixed rule, not by hand.

## Setup

- Date: 30 July 2024, 15-minute sun path, clear-sky weights.
- Main profile reference: 1024-px first-hit Cycles; 288-px membership check.
- Selection rule: among the bolls in the full-day 1024-px reference top 21 that
  are absent from the noon 1024-px top 21, take the largest full-day reference
  gain.
- Variables: ΔA_t = A_defol,t − A_intact,t (visible-area difference) and
  ΔD_t = ΔA_t·I(el_t)·Δt (irradiance-weighted contribution; Δt=0.25 h, unit m²·h).

## Results

- Selected boll: **187** (plant 12, height 0.506 m).
- Full-day reference gain: 0.005915 m²·h. Noon contribution: 0.000009 m²·h
  (0.15% of the daily gain).
- It is in the full-day 288-px top 21 and absent from the noon 288-px top 21.
- Weighted gain peaks at 10:00 h local clock time (UTC+8; solar elevation
  31.0°); the first third of the sampled daylight interval (~7:30–12:00) carries
  69.2% of the weighted gain. The visible-area difference peaks at the first
  morning sample (07:30 h).
- Among the 13 top-21 bolls missed by the noon snapshot on 30 July, 10 peak
  between 9 and 11.5 h.

## Conclusion

- The noon snapshot misses bolls whose weighted gain occurs mainly in the
  morning; the example's noon contribution is only 0.15% of its daily gain.
- The pattern is not confined to one boll: 10 of the 13 missed top-21 bolls
  peak in the 9–11.5 h window.
- The full trajectory matters because it samples these non-noon directions; this
  conclusion is for the tested 30 July geometry and is not extrapolated to
  other dates.

## Limitations

- One date and one rule-based canopy; the 30 September noon snapshot is close
  to the full-day selection.
- One example is shown in the figure, with the distribution of all 13 missed
  bolls in the JSON.
- The per-direction profile uses the 1024-px reference; the 288-px result is
  only a membership check.

## Reproduction

```bash
python tools/analyze_example_boll.py
```

The script needs the 30 July 1024-px ID renders under `out/daily/2024-07-30/`;
rerun the daily benchmark if they are not present.
