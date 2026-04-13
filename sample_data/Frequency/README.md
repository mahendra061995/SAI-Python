# Frequency / Depression Data Directory

Place the `Depression.csv` metadata file here.

## File: `Depression.csv`

No header row.  Each row corresponds to one LPS (Low Pressure System) event
and must appear in the **same sequential order** as the track files are
processed (year loop outer, system loop inner).

| Column | Description                                    |
|--------|------------------------------------------------|
| 0      | Year code (integer, e.g. `180`)                |
| 1      | System number (1-based integer, e.g. `1`)      |
| 2      | Intensity category: `1`=Low, `2`=Depression, `3`=Deep Depression |

## Intensity Categories and Weighting Factors

| Category | Name              | Wind Speed Range (m/s) | Weighting Factor |
|----------|-------------------|------------------------|-----------------|
| 1        | Low               | 0 – 8.5                | 4.25            |
| 2        | Depression        | 8.5 – 13.5             | 11.0            |
| 3        | Deep Depression   | > 13.5                 | 20.0            |

## Example: `Depression.csv`

```
180,1,1
180,2,2
180,3,1
181,1,3
181,2,2
...
```
