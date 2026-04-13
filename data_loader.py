"""
data_loader.py
==============
Data input/output utilities for the SAI calculation pipeline.

Responsibilities
----------------
* Load LPS track CSV files (``Track_YY_JJ.csv``)
* Load LPS metadata from ``Depression.csv``
* Write results to a NetCDF4 file
* Optionally export the mean-SAI grid to CSV

Track CSV format (columns, 0-indexed)
--------------------------------------
col 0 – time index / flag  (must be >= 0 for valid points, matching MATLAB
         ``if(A(k,1) >= 0)``)
col 1 – longitude  (degrees East)
col 2 – latitude   (degrees North)

Depression.csv format (columns, 0-indexed)
-------------------------------------------
col 0 – year code   (integer, must match ``i`` in the year loop)
col 1 – system number (integer, must match ``j`` in the system loop)
col 2 – intensity category (1 = Low, 2 = Depression, 3 = Deep Depression)
"""

import logging
import os
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
import pandas as pd
import netCDF4 as nc

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Track file helpers
# ---------------------------------------------------------------------------

def build_track_filename(tracks_dir: str, year_code: int, sys_idx: int) -> str:
    """
    Build the full path to a track CSV file.

    Replicates the MATLAB expression::

        "Tracks_geo_wind/" + "Track_" + sprintf('%0.2i', i) + "_" + string(j) + ".csv"

    Note that ``sprintf('%0.2i', i)`` in MATLAB pads to a minimum of 2 digits,
    so year codes >= 100 are **not** truncated (e.g. 180 → "180").

    Parameters
    ----------
    tracks_dir : str
        Directory containing the track files.
    year_code : int
        Numeric year code (e.g. 180).
    sys_idx : int
        System/LPS index (1-based, matching MATLAB).

    Returns
    -------
    str
        Absolute path to the expected CSV file.
    """
    # MATLAB sprintf('%0.2i', i) – minimum 2 chars, zero-padded
    year_str = f"{year_code:02d}"
    filename = f"Track_{year_str}_{sys_idx}.csv"
    return os.path.join(tracks_dir, filename)


def count_systems_in_year(tracks_dir: str, year_code: int, max_systems: int) -> int:
    """
    Scan for existing track files and return the index of the last one found.

    Replicates the MATLAB loop::

        for j=1:50
            if exist(filename, 'file') == 2
                num = j;
            end
        end

    Parameters
    ----------
    tracks_dir : str
        Directory containing the track files.
    year_code : int
        Year code to search for.
    max_systems : int
        Upper bound on the system index to check.

    Returns
    -------
    int
        The last system index for which a file was found (1-based).
        Returns 0 if no files were found.
    """
    num = 0
    for j in range(1, max_systems + 1):
        path = build_track_filename(tracks_dir, year_code, j)
        if os.path.isfile(path):
            num = j
    return num


def load_track(filepath: str) -> Optional[np.ndarray]:
    """
    Load a track CSV file into a NumPy array.

    Parameters
    ----------
    filepath : str
        Full path to the CSV file.

    Returns
    -------
    numpy.ndarray or None
        Array with shape (n_points, n_cols), or ``None`` if the file
        cannot be read or is empty.
    """
    try:
        data = pd.read_csv(filepath, header=None).values.astype(float)
        if data.size == 0:
            logger.warning("Empty track file: %s", filepath)
            return None
        return data
    except Exception as exc:  # pylint: disable=broad-except
        logger.error("Failed to load track file %s: %s", filepath, exc)
        return None


# ---------------------------------------------------------------------------
# Depression (metadata) file helpers
# ---------------------------------------------------------------------------

def load_depression_file(filepath: str) -> pd.DataFrame:
    """
    Load the Depression.csv metadata file.

    The file is expected to have **at least** three columns (no header):

    * Column 0 – year code
    * Column 1 – system number (1-based)
    * Column 2 – intensity category (1, 2, or 3)

    Parameters
    ----------
    filepath : str
        Full path to ``Depression.csv``.

    Returns
    -------
    pandas.DataFrame
        DataFrame with columns ``['year', 'sys', 'category']``.

    Raises
    ------
    FileNotFoundError
        If the file does not exist.
    ValueError
        If the file has fewer than 3 columns or contains non-numeric data.
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(
            f"Depression file not found: {filepath}\n"
            "Please ensure 'sample_data/Frequency/Depression.csv' exists."
        )

    try:
        df = pd.read_csv(filepath, header=None, usecols=[0, 1, 2])
    except Exception as exc:  # pylint: disable=broad-except
        raise ValueError(f"Cannot read Depression file '{filepath}': {exc}") from exc

    df.columns = ["year", "sys", "category"]

    # Coerce to int; raise informative error on failure
    for col in df.columns:
        try:
            df[col] = df[col].astype(int)
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Column '{col}' in Depression file contains non-integer values: {exc}"
            ) from exc

    valid_cats = {1, 2, 3}
    unknown = set(df["category"].unique()) - valid_cats
    if unknown:
        logger.warning(
            "Depression file contains unknown intensity categories: %s. "
            "These rows will produce no weighting.",
            unknown,
        )

    logger.info("Loaded Depression file: %d rows from '%s'", len(df), filepath)
    return df


def get_depression_row(
    depression_df: pd.DataFrame, row_index: int
) -> Tuple[int, int, int]:
    """
    Return the (year, sys, category) tuple at the given 0-based row index.

    This mirrors the MATLAB sequential counter ``z`` used to walk through
    ``Z = csvread('Frequency/Depression.csv')``.

    Parameters
    ----------
    depression_df : pandas.DataFrame
        DataFrame returned by :func:`load_depression_file`.
    row_index : int
        0-based row index (equivalent to MATLAB's ``z-1`` after ``z=z+1``).

    Returns
    -------
    tuple of (int, int, int)
        ``(year_code, system_number, intensity_category)``

    Raises
    ------
    IndexError
        If ``row_index`` exceeds the number of rows in the file.
    """
    if row_index >= len(depression_df):
        raise IndexError(
            f"Depression file row index {row_index} is out of range "
            f"(file has {len(depression_df)} rows). "
            "Check that Depression.csv covers all years and systems."
        )
    row = depression_df.iloc[row_index]
    return int(row["year"]), int(row["sys"]), int(row["category"])


# ---------------------------------------------------------------------------
# NetCDF4 output
# ---------------------------------------------------------------------------

def save_netcdf(
    output_path: str,
    lon: np.ndarray,
    lat: np.ndarray,
    years: np.ndarray,
    sai_3d: np.ndarray,
    sai_mean: np.ndarray,
) -> None:
    """
    Write SAI results to a NetCDF4 file.

    The file contains five variables:

    * ``lon``      – 1-D longitude coordinate  (degrees East)
    * ``lat``      – 1-D latitude coordinate   (degrees North)
    * ``year``     – 1-D year index coordinate (1, 2, …, ntime)
    * ``SAI``      – 3-D array (lon × lat × year), yearly normalised SAI
    * ``SAI_mean`` – 2-D array (lon × lat), mean SAI across all years

    Parameters
    ----------
    output_path : str
        Full path to the output ``.nc`` file.
    lon : numpy.ndarray
        1-D longitude array, shape (nlon,).
    lat : numpy.ndarray
        1-D latitude array, shape (nlat,).
    years : numpy.ndarray
        1-D year-index array, shape (ntime,).
    sai_3d : numpy.ndarray
        3-D SAI array, shape (nlon, nlat, ntime).  NaN where value is zero.
    sai_mean : numpy.ndarray
        2-D mean SAI array, shape (nlon, nlat).  NaN where value is zero.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    nlon = len(lon)
    nlat = len(lat)
    ntime = len(years)

    logger.info("Writing NetCDF4 file: %s", output_path)

    with nc.Dataset(output_path, "w", format="NETCDF4") as ds:
        # ---- Dimensions ----
        ds.createDimension("lon", nlon)
        ds.createDimension("lat", nlat)
        ds.createDimension("year", ntime)  # could be Unlimited; fixed here for simplicity

        # ---- Coordinate variables ----
        v_lon = ds.createVariable("lon", "f4", ("lon",))
        v_lon.units = "degrees_east"
        v_lon.long_name = "Longitude"
        v_lon[:] = lon.astype("f4")

        v_lat = ds.createVariable("lat", "f4", ("lat",))
        v_lat.units = "degrees_north"
        v_lat.long_name = "Latitude"
        v_lat[:] = lat.astype("f4")

        v_year = ds.createVariable("year", "i4", ("year",))
        v_year.units = "year index"
        v_year.long_name = "year"
        v_year[:] = years.astype("i4")

        # ---- SAI 3-D variable ----
        v_sai = ds.createVariable(
            "SAI", "f4", ("lon", "lat", "year"), fill_value=np.nan
        )
        v_sai.units = "NA"
        v_sai.long_name = "Synoptic Activity Index"
        v_sai[:] = sai_3d.astype("f4")

        # ---- SAI_mean 2-D variable ----
        v_mean = ds.createVariable(
            "SAI_mean", "f4", ("lon", "lat"), fill_value=np.nan
        )
        v_mean.units = "NA"
        v_mean.long_name = "Synoptic Activity Index mean"
        v_mean[:] = sai_mean.astype("f4")

    logger.info("NetCDF4 file written successfully: %s", output_path)


# ---------------------------------------------------------------------------
# Optional CSV export
# ---------------------------------------------------------------------------

def save_mean_csv(output_path: str, sai_mean: np.ndarray) -> None:
    """
    Export the 2-D SAI_mean array to a CSV file.

    Parameters
    ----------
    output_path : str
        Full path to the output CSV file.
    sai_mean : numpy.ndarray
        2-D array of shape (nlon, nlat).
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    np.savetxt(output_path, sai_mean, delimiter=",")
    logger.info("SAI_mean CSV saved: %s", output_path)
