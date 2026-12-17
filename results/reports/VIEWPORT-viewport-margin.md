# Experiment report — Full-day projection viewport audit

*Paper:* §3.2, §4.1.  
*Data:* [`results/viewport/viewport.json`](../viewport/viewport.json).

> Tables are read from the JSON file above; the JSON is authoritative.

## Purpose

Are organs numerically cropped by the orthographic viewport over a complete solar trajectory? This
is separate from the finite-canopy boundary effect of having only two rows of seven plants.

## Setup

- E3 cases: 30 July 2024, 15-minute steps, 55 sun positions; nine defoliation × topping combinations;
  1.8 m viewport (288 px).
- E1 cases: 30 June 2024, fixed azimuth 135°, four solar elevations; three canopies; 1.6 m viewport.
- For each sun direction, all triangle vertices are projected into the sun-view camera frame; the
  reported margin is half the viewport width minus max(|u|, |v|).

## Results

| Scope | Cases | Clipped positions | Minimum margin (m) | Max |u| / |v| (m) |
|---|---:|---:|---:|---:|
| E3 full-day | 9 | 0 | +0.0609 | 0.7707 / 0.8391 |
| `d0_t15`, `d60_t15` | 2 | 0 | +0.1293 | 0.7707 / 0.5860 |
| E1 fixed azimuth | 3 | 0 | +0.0619 | 0.7275 / 0.7381 |

## Conclusion

- No tested case is cropped by the numerical viewport; the production E3 framing has a positive
  margin at every sun position.
- The 2-row × 7-plant scene still omits neighboring rows and a periodic boundary; this audit does not
  remove that finite-canopy limitation.

## Limitations

- The audit checks projected geometry, not occlusion or radiative-transfer error.
- E1 is checked at a single azimuth; the E1 sweep is treated as a fixed-azimuth visual example.

## Reproduction

```bash
python tools/check_viewport.py
```
