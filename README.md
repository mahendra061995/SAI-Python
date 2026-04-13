# SAI-Python

Python implementation of the **Synoptic Activity Index (SAI)** calculation,
converted from the original MATLAB code with support for multiple experiments
and different initial year codes.

---

## Table of Contents

1. [Background](#background)
2. [Directory Structure](#directory-structure)
3. [Installation](#installation)
4. [Input Data Format](#input-data-format)
5. [Usage](#usage)
6. [Configuration Reference](#configuration-reference)
7. [Output Files](#output-files)
8. [MATLAB → Python Mapping](#matlab--python-mapping)
9. [Algorithm Details](#algorithm-details)

---

## Background

The **Synoptic Activity Index (SAI)** measures Low Pressure System (LPS) activity
at a given location by accounting for the number *and* intensity of LPS events
(Ajayamohan et al., 2010).

It is computed on a **3°×3° grid** over the Indian monsoon domain
(lon 66–99°E, lat 4.5–31.5°N).  Each LPS track point is assigned a weighting
factor based on its intensity category (Table S1 below), and the weighted
contributions are summed over all monsoon-season (June–September) days to
produce an annual SAI for each grid cell.

### LPS Intensity Categories and Weighting Factors

| Category | Name            | Wind Speed Range (m/s) | Weighting Factor |
|----------|-----------------|------------------------|-----------------|
| 1        | Lows            | 0 – 8.5                | 4.25            |
| 2        | Depressions     | 8.5 – 13.5             | 11.0            |
| 3        | Deep Depressions| > 13.5                 | 20.0            |

---

## Directory Structure

```
SAI-Python/
├── config.py                 # ExperimentConfig class and grid/algorithm constants
├── sai_calculator.py         # Core SAI algorithm (SAICalculator class)
├── data_loader.py            # CSV and NetCDF4 I/O utilities
├── visualizer.py             # Contour-plot visualization
├── main.py                   # Entry point – three pre-defined experiments
├── example_experiments.py    # Additional pre-configured experiment examples
├── requirements.txt          # Python dependencies
├── README.md                 # This file
└── sample_data/
    ├── Tracks_geo_wind/      # LPS track CSV files  (Track_YY_JJ.csv)
    └── Frequency/
        └── Depression.csv    # LPS metadata (year, system, category)
```

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/mahendra061995/SAI-Python.git
cd SAI-Python

# 2. Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

### Optional dependencies

| Package     | Purpose                                  |
|-------------|------------------------------------------|
| `geopandas` | Shapefile overlay in contour plots       |
| `cartopy`   | Alternative shapefile overlay            |

---

## Input Data Format

### Track files (`sample_data/Tracks_geo_wind/Track_YY_JJ.csv`)

* No header row
* Columns (0-indexed):

  | Col | Description                           |
  |-----|---------------------------------------|
  | 0   | Time flag (≥ 0 = valid point)         |
  | 1   | Longitude (degrees East)              |
  | 2   | Latitude (degrees North)              |

* File naming: `Track_<year_code>_<sys_idx>.csv`
  * `<year_code>` – zero-padded to ≥2 digits (e.g. `180`, `181`)
  * `<sys_idx>` – 1-based system number (e.g. `1`, `2`, …)

### Depression metadata (`sample_data/Frequency/Depression.csv`)

* No header row
* Must be ordered: outer loop by year code, inner loop by system number
  (same order as the track files are processed)

  | Col | Description                                      |
  |-----|--------------------------------------------------|
  | 0   | Year code (integer)                              |
  | 1   | System number (1-based integer)                  |
  | 2   | Intensity category (`1`=Low, `2`=Dep., `3`=Deep) |

---

## Usage

### Run all pre-defined experiments

```bash
python main.py
```

### Run a single experiment

```python
from config import ExperimentConfig
from sai_calculator import SAICalculator

# Replicate the original MATLAB code: years 180–209
config = ExperimentConfig(
    start_year_code=180,
    num_years=30,
    output_dir="SAI_exp1",
    save_csv=True,
    save_plot=True,
)

calc = SAICalculator(config)
calc.run()

# Access results
import numpy as np
print("SAI_mean shape:", calc.sai_mean.shape)        # (12, 10)
print("SAI_3D  shape:", calc.sai_3d.shape)           # (12, 10, 30)
print("Max SAI_mean:", np.nanmax(calc.sai_mean))
```

### Run multiple experiments with different initial years

```python
from config import ExperimentConfig
from sai_calculator import SAICalculator

experiments = [
    ExperimentConfig(start_year_code=180, num_years=30, output_dir="SAI_exp1"),
    ExperimentConfig(start_year_code=200, num_years=25, output_dir="SAI_exp2"),
    ExperimentConfig(start_year_code=150, num_years=40, output_dir="SAI_exp3"),
]

for config in experiments:
    calc = SAICalculator(config)
    calc.run()
    print(f"Completed: {config}")
```

### Use the example_experiments module

```bash
python example_experiments.py
```

---

## Configuration Reference

All parameters are set via `ExperimentConfig` in `config.py`.

| Parameter             | Type    | Default                                   | Description                             |
|-----------------------|---------|-------------------------------------------|-----------------------------------------|
| `start_year_code`     | `int`   | `180`                                     | First year code (inclusive)             |
| `num_years`           | `int`   | `30`                                      | Number of years to process              |
| `tracks_dir`          | `str`   | `sample_data/Tracks_geo_wind`             | Directory with track CSV files          |
| `depression_file`     | `str`   | `sample_data/Frequency/Depression.csv`    | Path to Depression.csv                  |
| `output_dir`          | `str`   | `SAI_output`                              | Output directory                        |
| `normalization_factor`| `float` | `4.0`                                     | Divisor applied to raw SAI accumulation |
| `weighting_factors`   | `dict`  | `{1: 4.25, 2: 11.0, 3: 20.0}`           | Category → weighting factor mapping     |
| `max_systems_per_year`| `int`   | `50`                                      | Upper bound on LPS systems per year     |
| `lat_start/stop/step` | `float` | `4.5 / 31.5 / 3.0`                       | Grid latitude range                     |
| `lon_start/stop/step` | `float` | `66.0 / 99.0 / 3.0`                      | Grid longitude range                    |
| `save_csv`            | `bool`  | `False`                                   | Export SAI_mean as CSV                  |
| `save_plot`           | `bool`  | `False`                                   | Save contour plot as PNG                |

---

## Output Files

All output files are written to `output_dir/`:

| File                 | Format  | Description                                        |
|----------------------|---------|----------------------------------------------------|
| `SAI_with_year.nc`   | NetCDF4 | Primary output with `SAI` (3-D) and `SAI_mean` (2-D) |
| `SAI_index.csv`      | CSV     | `SAI_mean` grid (only when `save_csv=True`)        |
| `SAI_mean_plot.png`  | PNG     | Contour plot of `SAI_mean` (only when `save_plot=True`) |

### NetCDF4 variables

| Variable   | Dimensions          | Units         | Description                         |
|------------|---------------------|---------------|-------------------------------------|
| `lon`      | `(lon,)`            | degrees_east  | Longitude coordinate                |
| `lat`      | `(lat,)`            | degrees_north | Latitude coordinate                 |
| `year`     | `(year,)`           | year index    | Year index (1, 2, …, ntime)       |
| `SAI`      | `(lon, lat, year)`  | NA            | Yearly SAI normalised by 4          |
| `SAI_mean` | `(lon, lat)`        | NA            | Mean SAI across all years           |

---

## MATLAB → Python Mapping

| MATLAB               | Python                              |
|----------------------|-------------------------------------|
| `lat = 4.5:3:31.5`  | `np.arange(4.5, 34.5, 3.0)`        |
| `lon = 66:3:99`     | `np.arange(66, 102, 3.0)`          |
| `SAI = zeros(nlon,nlat)` | `np.zeros((nlon, nlat))`      |
| `SAI2 = zeros(nlon,nlat,ntime)` | `np.zeros((nlon, nlat, ntime))` |
| `csvread(filename)`  | `pd.read_csv(filename, header=None)` |
| `exist(f,'file')==2` | `os.path.isfile(f)`                |
| `sprintf('%0.2i',i)` | `f"{i:02d}"`                       |
| `nccreate` / `ncwrite` | `netCDF4.Dataset`               |
| `disp('Error')`      | `logger.error(...)`                |
| `mean(C, 3)`         | `np.mean(arr, axis=2)`             |
| 1-based index `i-333` | 0-based `year_idx`                |

---

## Algorithm Details

1. **Grid definition** – 3°×3° grid: lat ∈ [4.5, 31.5], lon ∈ [66, 99]
2. **Initialise** `SAI_3D` with zeros (shape: nlon × nlat × ntime)
3. **Year loop** (start_year_code … end_year_code):
   - Reset per-year accumulator `SAI` to zeros
   - Find the number of systems with existing track files
   - For each system:
     - Read intensity category and weighting factor from `Depression.csv`
     - Load track file
     - For each valid track point: find the containing grid cell and add
       the weighting factor to `SAI[ii, jj]`
   - Store `SAI` into `SAI_3D[:, :, year_idx]`
4. **Normalise**: `SAI_3D /= 4`
5. **Mean**: `SAI_mean = np.mean(SAI_3D, axis=2)`
6. **NaN conversion**: replace zeros with `NaN`
7. **Write** NetCDF4 (and optionally CSV / PNG)
