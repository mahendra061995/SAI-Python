"""
sai_calculator.py
=================
Core SAI (Synoptic Activity Index) calculation logic.

This module is a faithful Python translation of the original MATLAB script with
the following improvements over the MATLAB original:

* 0-based indexing handled transparently inside the class.
* Year-by-year accumulator ``SAI`` is reset to zeros at the start of each year
  (as in the MATLAB code).
* Weighting factor lookup uses a dictionary instead of if/elseif chains.
* NaN conversion is done with numpy boolean indexing instead of nested loops.
* Logging replaces ``disp()``.
* Modular structure makes it straightforward to run multiple experiments.

MATLAB → Python variable mapping
---------------------------------
MATLAB          Python (SAICalculator)
-----------     ----------------------
lat             self.lat          (numpy array, shape (nlat,))
lon             self.lon          (numpy array, shape (nlon,))
time            self.year_indices (1-based, shape (ntime,))
nlat            self.nlat
nlon            self.nlon
ntime           self.ntime
SAI             sai_acc           (per-year accumulator, shape (nlon, nlat))
SAI2            self.sai_3d       (all years, shape (nlon, nlat, ntime))
B               sai_mean_raw      (mean before NaN conversion)
B1              self.sai_mean     (mean after NaN conversion)
C               sai_3d_norm       (normalised SAI2)
C1              self.sai_3d       (after NaN conversion, stored in-place)
z               self._z           (sequential Depression.csv row counter)
zz              self._zz          (total grid-point counter, for logging)
"""

import logging
import os
from typing import Optional

import numpy as np

from config import ExperimentConfig
from data_loader import (
    build_track_filename,
    count_systems_in_year,
    get_depression_row,
    load_depression_file,
    load_track,
    save_mean_csv,
    save_netcdf,
)

logger = logging.getLogger(__name__)


class SAICalculator:
    """
    Calculates the Synoptic Activity Index (SAI) for a given experiment.

    Usage
    -----
    >>> from config import ExperimentConfig
    >>> from sai_calculator import SAICalculator
    >>>
    >>> config = ExperimentConfig(start_year_code=180, num_years=30,
    ...                           output_dir='SAI_exp1')
    >>> calc = SAICalculator(config)
    >>> calc.run()

    After ``run()`` completes, the results are available as attributes:

    * ``calc.sai_3d``   – numpy array (nlon, nlat, ntime), NaN where zero
    * ``calc.sai_mean`` – numpy array (nlon, nlat), NaN where zero
    """

    def __init__(self, config: ExperimentConfig) -> None:
        self.config = config

        # ------------------------------------------------------------------ #
        # Build coordinate arrays (match MATLAB arange with inclusive stop)
        # ------------------------------------------------------------------ #
        # MATLAB: lat = 4.5:3:31.5  →  [4.5, 7.5, ..., 31.5]
        # numpy arange excludes stop, so add a small epsilon
        self.lat: np.ndarray = np.arange(
            config.lat_start,
            config.lat_stop + config.lat_step * 0.5,
            config.lat_step,
        )
        self.lon: np.ndarray = np.arange(
            config.lon_start,
            config.lon_stop + config.lon_step * 0.5,
            config.lon_step,
        )

        self.nlat: int = len(self.lat)   # 10
        self.nlon: int = len(self.lon)   # 12
        self.ntime: int = config.num_years  # 30

        # 1-based year indices stored in the NetCDF (matches MATLAB ``time=1:1:30``)
        self.year_indices: np.ndarray = np.arange(1, self.ntime + 1, dtype=int)

        # ------------------------------------------------------------------ #
        # Output arrays (initialised to zeros; NaN conversion done at end)
        # ------------------------------------------------------------------ #
        # SAI_3D – accumulates per-year normalised SAI
        self.sai_3d: np.ndarray = np.zeros(
            (self.nlon, self.nlat, self.ntime), dtype=float
        )
        # SAI_mean – average across all years
        self.sai_mean: Optional[np.ndarray] = None

        # ------------------------------------------------------------------ #
        # Sequential counters (mirror MATLAB ``z`` and ``zz``)
        # ------------------------------------------------------------------ #
        self._z: int = 0    # next Depression.csv row index (0-based)
        self._zz: int = 0   # total grid-point contributions (logging only)

        logger.info("Initialised %s", config)
        logger.info(
            "Grid: lon %s … %s (%d pts), lat %s … %s (%d pts)",
            self.lon[0], self.lon[-1], self.nlon,
            self.lat[0], self.lat[-1], self.nlat,
        )

    # ------------------------------------------------------------------ #
    # Public interface
    # ------------------------------------------------------------------ #

    def run(self) -> None:
        """
        Execute the full SAI calculation pipeline and write output files.

        Steps
        -----
        1. Load Depression.csv
        2. Iterate over each year:
           a. Reset the per-year SAI accumulator
           b. Find the number of LPS systems for this year
           c. For each system: load track, apply weighting, bin to grid
           d. Store the year's SAI in SAI_3D
        3. Normalise SAI_3D by dividing by the normalization_factor
        4. Compute SAI_mean as the mean across years (axis 2)
        5. Replace zeros with NaN
        6. Write NetCDF4 (and optionally CSV / plot)
        """
        logger.info("=== SAI calculation started ===")

        # Step 1 – load metadata
        depression_df = load_depression_file(self.config.depression_file)

        # Step 2 – year loop
        for year_idx_0based, year_code in enumerate(self.config.year_codes):
            self._process_year(year_idx_0based, year_code, depression_df)

        # Step 3 – normalise (C = SAI2 / 4)
        self.sai_3d /= self.config.normalization_factor

        # Step 4 – mean across years (B = mean(C, 3) in MATLAB)
        sai_mean_raw: np.ndarray = np.mean(self.sai_3d, axis=2)

        # Step 5 – replace zeros with NaN
        self.sai_3d = np.where(self.sai_3d == 0, np.nan, self.sai_3d)
        self.sai_mean = np.where(sai_mean_raw == 0, np.nan, sai_mean_raw)

        logger.info(
            "Total grid-point contributions: %d  |  Depression rows consumed: %d",
            self._zz,
            self._z,
        )

        # Step 6 – write output
        self._write_output()

        logger.info("=== SAI calculation completed ===")

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #

    def _process_year(
        self,
        year_idx_0based: int,
        year_code: int,
        depression_df,
    ) -> None:
        """
        Process one year: iterate over all LPS systems and accumulate SAI.

        Parameters
        ----------
        year_idx_0based : int
            0-based index into SAI_3D's time axis  (MATLAB: ``i - start_year``).
        year_code : int
            The numeric year code (e.g. 180, …, 209).
        depression_df : pandas.DataFrame
            Full Depression.csv data as returned by
            :func:`data_loader.load_depression_file`.
        """
        logger.debug("Processing year_code=%d  (time_idx=%d)", year_code, year_idx_0based)

        # Reset per-year accumulator (MATLAB: SAI = zeros(nlon, nlat))
        sai_acc: np.ndarray = np.zeros((self.nlon, self.nlat), dtype=float)

        # Find the last system index with an existing track file
        num_systems = count_systems_in_year(
            self.config.tracks_dir, year_code, self.config.max_systems_per_year
        )

        if num_systems == 0:
            logger.warning(
                "No track files found for year_code=%d in '%s'. "
                "Year will contribute zeros to SAI_3D.",
                year_code,
                self.config.tracks_dir,
            )
            self.sai_3d[:, :, year_idx_0based] = sai_acc
            return

        logger.debug("  year_code=%d → %d systems found", year_code, num_systems)

        # Iterate over each system (1-based, matching MATLAB)
        for sys_idx in range(1, num_systems + 1):
            self._process_system(sai_acc, year_code, sys_idx, depression_df)

        # Store this year's SAI in the 3-D array
        # (MATLAB: SAI2(:,:,i - start_year + 1) = SAI)
        self.sai_3d[:, :, year_idx_0based] = sai_acc

    def _process_system(
        self,
        sai_acc: np.ndarray,
        year_code: int,
        sys_idx: int,
        depression_df,
    ) -> None:
        """
        Process one LPS system: load its track and add contributions to the
        per-year SAI accumulator.

        Parameters
        ----------
        sai_acc : numpy.ndarray
            Per-year accumulator array (nlon, nlat) – modified in-place.
        year_code : int
            Numeric year code (e.g. 180).
        sys_idx : int
            System index (1-based, matching MATLAB ``j``).
        depression_df : pandas.DataFrame
            Full Depression.csv data.
        """
        # Read the next row from Depression.csv (mirrors MATLAB counter z)
        dep_year, dep_sys, dep_cat = get_depression_row(depression_df, self._z)
        self._z += 1

        # Validate that the Depression.csv row matches the expected year/system
        # (MATLAB: if((year==i) & (sys==j)) ... else disp('Error'))
        if dep_year != year_code or dep_sys != sys_idx:
            logger.error(
                "Depression.csv mismatch at row %d: "
                "expected (year=%d, sys=%d), got (year=%d, sys=%d). "
                "Skipping system.",
                self._z - 1,
                year_code,
                sys_idx,
                dep_year,
                dep_sys,
            )
            return

        # Look up weighting factor for this intensity category
        weighting = self.config.weighting_factors.get(dep_cat)
        if weighting is None:
            logger.warning(
                "Unknown intensity category %d for year=%d sys=%d. "
                "Skipping system.",
                dep_cat,
                year_code,
                sys_idx,
            )
            return

        # Load track data
        filepath = build_track_filename(
            self.config.tracks_dir, year_code, sys_idx
        )
        track_data = load_track(filepath)
        if track_data is None:
            logger.warning(
                "Could not load track file '%s'. Skipping system.", filepath
            )
            return

        # Bin each track point to the grid and accumulate
        # (MATLAB: for k=1:n  if A(k,1)>=0 ...)
        self._bin_track(sai_acc, track_data, weighting)

    def _bin_track(
        self,
        sai_acc: np.ndarray,
        track_data: np.ndarray,
        weighting: float,
    ) -> None:
        """
        Bin track points to the 3°×3° grid and add the weighting factor.

        This replicates the innermost MATLAB double loop::

            for ii = 1:nlon-1
                a = lon(ii);  b = lon(ii+1)
                if a <= A(k,2) <= b
                    for jj = 1:nlat-1
                        c = lat(jj);  d = lat(jj+1)
                        if c <= A(k,3) <= d
                            SAI(ii, jj) += in

        Note: MATLAB indices run from 1 to nlon-1 / nlat-1, so in Python
        the bins are 0 to nlon-2 / nlat-2.  The last column (nlon-1) and
        the last row (nlat-1) of the array are never filled here – they
        remain zero (then become NaN after the zero-to-NaN conversion).

        The implementation uses ``np.searchsorted`` to locate the correct bin
        indices in O(log n) time instead of the original O(nlon × nlat) nested
        loops, while preserving identical numerical results.

        Parameters
        ----------
        sai_acc : numpy.ndarray
            Per-year SAI accumulator (nlon, nlat) – modified in-place.
        track_data : numpy.ndarray
            Track array (n_points, n_cols).
        weighting : float
            Weighting factor for the LPS intensity category.
        """
        # Filter to valid rows only (MATLAB: if A(k,1) >= 0)
        valid_mask = track_data[:, 0] >= 0
        valid_rows = track_data[valid_mask]

        if valid_rows.size == 0:
            return

        pt_lons = valid_rows[:, 1]
        pt_lats = valid_rows[:, 2]

        # np.searchsorted with 'right' side matches the MATLAB condition
        # lon(ii) <= pt_lon <= lon(ii+1)  for ii in 1..nlon-1
        # i.e. the point must be strictly within the half-open interval
        # [lon[ii], lon[ii+1]].  We use 'right' so the returned index is
        # the upper edge bin; subtracting 1 gives the lower edge index (ii).
        lon_idx = np.searchsorted(self.lon, pt_lons, side="right") - 1
        lat_idx = np.searchsorted(self.lat, pt_lats, side="right") - 1

        for k in range(len(valid_rows)):
            ii = lon_idx[k]
            jj = lat_idx[k]

            # MATLAB loops only up to nlon-1 and nlat-1 (exclusive of last bin)
            # Replicate: valid bin indices are 0 … nlon-2 and 0 … nlat-2.
            # Also guard against points that fall exactly on the upper boundary:
            # MATLAB condition is (a <= pt <= b), so include the upper edge only
            # if it is the last interior edge (i.e. pt == lon[ii+1] <= lon[-2]).
            if not (0 <= ii < self.nlon - 1):
                continue
            if not (0 <= jj < self.nlat - 1):
                continue

            # Verify the point actually lies within [lon[ii], lon[ii+1]] and
            # [lat[jj], lat[jj+1]] (matches MATLAB's inclusive-on-both-sides
            # condition for edge cases handled differently by searchsorted).
            if not (self.lon[ii] <= pt_lons[k] <= self.lon[ii + 1]):
                continue
            if not (self.lat[jj] <= pt_lats[k] <= self.lat[jj + 1]):
                continue

            sai_acc[ii, jj] += weighting
            self._zz += 1

    # ------------------------------------------------------------------ #
    # Output
    # ------------------------------------------------------------------ #

    def _write_output(self) -> None:
        """Write NetCDF4, optional CSV and optional plot."""
        os.makedirs(self.config.output_dir, exist_ok=True)

        nc_path = os.path.join(self.config.output_dir, "SAI_with_year.nc")
        save_netcdf(
            output_path=nc_path,
            lon=self.lon,
            lat=self.lat,
            years=self.year_indices,
            sai_3d=self.sai_3d,
            sai_mean=self.sai_mean,
        )

        if self.config.save_csv:
            csv_path = os.path.join(self.config.output_dir, "SAI_index.csv")
            save_mean_csv(csv_path, self.sai_mean)

        if self.config.save_plot:
            from visualizer import plot_sai_mean  # pylint: disable=import-outside-toplevel
            plot_path = os.path.join(self.config.output_dir, "SAI_mean_plot.png")
            plot_sai_mean(
                lon=self.lon,
                lat=self.lat,
                sai_mean=self.sai_mean,
                output_path=plot_path,
            )
