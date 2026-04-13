"""
config.py
=========
Configuration classes and parameters for the SAI (Synoptic Activity Index) calculation.

This module provides the ExperimentConfig class which encapsulates all parameters
needed to run a SAI calculation experiment, including year ranges, grid definitions,
weighting factors, and file paths.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, List


# ---------------------------------------------------------------------------
# Grid constants (match the MATLAB code)
# lat  = 4.5 : 3 : 31.5  →  10 values
# lon  = 66  : 3 : 99    →  12 values
# ---------------------------------------------------------------------------
DEFAULT_LAT_START: float = 4.5
DEFAULT_LAT_STOP: float = 31.5   # inclusive
DEFAULT_LAT_STEP: float = 3.0

DEFAULT_LON_START: float = 66.0
DEFAULT_LON_STOP: float = 99.0   # inclusive
DEFAULT_LON_STEP: float = 3.0

# Normalization factor used in the MATLAB code (C = SAI2 / 4)
NORMALIZATION_FACTOR: float = 4.0

# Weighting factors for each LPS intensity category (Table S1)
# Category 1 – Lows:              wind speed 0–8.5 m/s,   centroid = 4.25
# Category 2 – Depressions:       wind speed 8.5–13.5 m/s, centroid = 11
# Category 3 – Deep Depressions:  wind speed > 13.5 m/s,  centroid = 20
DEFAULT_WEIGHTING_FACTORS: Dict[int, float] = {1: 4.25, 2: 11.0, 3: 20.0}

# Monsoon season months (June–September)
MONSOON_MONTHS: List[int] = [6, 7, 8, 9]

# Default number of LPS systems to check per year when scanning for existing files
MAX_SYSTEMS_PER_YEAR: int = 50


@dataclass
class ExperimentConfig:
    """
    Configuration for a single SAI calculation experiment.

    Parameters
    ----------
    start_year_code : int
        The numeric year code of the first year in the experiment.
        Corresponds to the lower bound of the MATLAB ``i`` loop
        (e.g. 180 for the MATLAB ``for i=180:209`` loop).
    num_years : int
        Number of years to process (e.g. 30 for years 180–209).
    tracks_dir : str
        Path to the directory containing track CSV files
        (``Track_YY_JJ.csv``).
    depression_file : str
        Path to the ``Depression.csv`` file that contains LPS metadata
        (year code, system number, intensity category).
    output_dir : str
        Directory where output files (NetCDF, CSV, plots) will be saved.
    normalization_factor : float
        Divisor applied to the raw SAI accumulation array (default 4).
    weighting_factors : dict
        Mapping of intensity category → weighting factor.
        Default: ``{1: 4.25, 2: 11.0, 3: 20.0}``.
    max_systems_per_year : int
        Upper bound on the number of LPS systems searched per year when
        scanning for existing track files.
    lat_start, lat_stop, lat_step : float
        Grid latitude range and step size (degrees North).
    lon_start, lon_stop, lon_step : float
        Grid longitude range and step size (degrees East).
    save_csv : bool
        Whether to also export SAI_mean as a CSV file.
    save_plot : bool
        Whether to generate and save a contour plot of SAI_mean.

    Examples
    --------
    # Experiment 1 – replicates the MATLAB code for years 180–209
    >>> config1 = ExperimentConfig(start_year_code=180, num_years=30,
    ...                            output_dir='SAI_exp1')

    # Experiment 2 – different starting year
    >>> config2 = ExperimentConfig(start_year_code=200, num_years=25,
    ...                            output_dir='SAI_exp2')
    """

    # ------------------------------------------------------------------ #
    #  Required / commonly changed parameters
    # ------------------------------------------------------------------ #
    start_year_code: int = 180
    """First year code (inclusive) – lower bound of the year loop."""

    num_years: int = 30
    """Total number of years to process."""

    tracks_dir: str = os.path.join("sample_data", "Tracks_geo_wind")
    """Directory containing track CSV files (Track_YY_JJ.csv)."""

    depression_file: str = os.path.join("sample_data", "Frequency", "Depression.csv")
    """Path to the Depression.csv metadata file."""

    output_dir: str = "SAI_output"
    """Directory where all output files will be written."""

    # ------------------------------------------------------------------ #
    #  Algorithm parameters
    # ------------------------------------------------------------------ #
    normalization_factor: float = NORMALIZATION_FACTOR
    """Divisor applied to raw SAI values (matches MATLAB ``/4``)."""

    weighting_factors: Dict[int, float] = field(
        default_factory=lambda: dict(DEFAULT_WEIGHTING_FACTORS)
    )
    """Intensity-category → weighting-factor mapping."""

    max_systems_per_year: int = MAX_SYSTEMS_PER_YEAR
    """Maximum number of LPS systems searched per year."""

    # ------------------------------------------------------------------ #
    #  Grid parameters
    # ------------------------------------------------------------------ #
    lat_start: float = DEFAULT_LAT_START
    lat_stop: float = DEFAULT_LAT_STOP
    lat_step: float = DEFAULT_LAT_STEP

    lon_start: float = DEFAULT_LON_START
    lon_stop: float = DEFAULT_LON_STOP
    lon_step: float = DEFAULT_LON_STEP

    # ------------------------------------------------------------------ #
    #  Output options
    # ------------------------------------------------------------------ #
    save_csv: bool = False
    """Export SAI_mean as a CSV file in addition to NetCDF."""

    save_plot: bool = False
    """Generate and save a contour plot of SAI_mean."""

    # ------------------------------------------------------------------ #
    #  Derived properties (read-only)
    # ------------------------------------------------------------------ #
    @property
    def end_year_code(self) -> int:
        """Last year code (inclusive) – upper bound of the year loop."""
        return self.start_year_code + self.num_years - 1

    @property
    def year_codes(self) -> List[int]:
        """Ordered list of all year codes to be processed."""
        return list(range(self.start_year_code, self.end_year_code + 1))

    def __post_init__(self) -> None:
        """Validate configuration values after initialisation."""
        if self.num_years <= 0:
            raise ValueError(f"num_years must be > 0, got {self.num_years}")
        if self.normalization_factor <= 0:
            raise ValueError(
                f"normalization_factor must be > 0, got {self.normalization_factor}"
            )
        if not self.weighting_factors:
            raise ValueError("weighting_factors must not be empty")
        for cat, wt in self.weighting_factors.items():
            if wt <= 0:
                raise ValueError(
                    f"Weighting factor for category {cat} must be > 0, got {wt}"
                )

    def __str__(self) -> str:
        return (
            f"ExperimentConfig("
            f"years={self.start_year_code}–{self.end_year_code}, "
            f"num_years={self.num_years}, "
            f"output_dir='{self.output_dir}')"
        )
