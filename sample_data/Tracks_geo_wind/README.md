# Track Files Directory

Place LPS (Low Pressure System) track CSV files here.

## File Naming Convention

```
Track_YY_JJ.csv
```

Where:
- `YY` is the year code (zero-padded to at least 2 digits, e.g. `180`, `181`, …)
- `JJ` is the system index (1-based integer, e.g. `1`, `2`, …, `50`)

## CSV Format

No header row.  Each row represents one track point:

| Column | Description                                      |
|--------|--------------------------------------------------|
| 0      | Time index / flag (`>= 0` marks a valid point)   |
| 1      | Longitude (degrees East)                         |
| 2      | Latitude  (degrees North)                        |

Additional columns are ignored.

## Example File: `Track_180_1.csv`

```
0,72.5,15.3
1,73.1,15.8
2,73.9,16.4
3,74.6,17.1
```
