"""
main.py
=======
Entry point for the SAI (Synoptic Activity Index) calculation pipeline.

This script demonstrates how to configure and run multiple experiments with
different year ranges.  Each experiment produces its own NetCDF4 output file
in a dedicated output directory.

Usage
-----
    python main.py

Or run a specific experiment by calling its function directly:

    python -c "from main import run_experiment1; run_experiment1()"

Directory layout expected before running
-----------------------------------------
    sample_data/
    ├── Tracks_geo_wind/
    │   ├── Track_180_1.csv
    │   ├── Track_180_2.csv
    │   └── ...
    └── Frequency/
        └── Depression.csv
"""

import logging
import sys

from config import ExperimentConfig
from sai_calculator import SAICalculator

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s – %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Experiment definitions
# ---------------------------------------------------------------------------


def run_experiment1() -> SAICalculator:
    """
    Experiment 1 – Years 180 to 209 (30 years).

    This replicates the original MATLAB code exactly:
    ``for i = 180:209``

    Returns
    -------
    SAICalculator
        The calculator instance after ``run()`` has been called.
        Inspect ``.sai_mean`` and ``.sai_3d`` for the results.
    """
    config = ExperimentConfig(
        start_year_code=180,
        num_years=30,
        tracks_dir="sample_data/Tracks_geo_wind",
        depression_file="sample_data/Frequency/Depression.csv",
        output_dir="SAI_exp1",
        save_csv=True,
        save_plot=True,
    )
    logger.info("--- Experiment 1 ---")
    logger.info("%s", config)

    calc = SAICalculator(config)
    calc.run()
    return calc


def run_experiment2() -> SAICalculator:
    """
    Experiment 2 – Years 200 to 224 (25 years).

    Demonstrates how to shift the starting year code to analyse a
    different 25-year period.

    Returns
    -------
    SAICalculator
        The calculator instance after ``run()`` has been called.
    """
    config = ExperimentConfig(
        start_year_code=200,
        num_years=25,
        tracks_dir="sample_data/Tracks_geo_wind",
        depression_file="sample_data/Frequency/Depression.csv",
        output_dir="SAI_exp2",
        save_csv=True,
        save_plot=True,
    )
    logger.info("--- Experiment 2 ---")
    logger.info("%s", config)

    calc = SAICalculator(config)
    calc.run()
    return calc


def run_experiment3() -> SAICalculator:
    """
    Experiment 3 – Years 150 to 189 (40 years).

    Demonstrates a longer 40-year experiment with a custom year range.

    Returns
    -------
    SAICalculator
        The calculator instance after ``run()`` has been called.
    """
    config = ExperimentConfig(
        start_year_code=150,
        num_years=40,
        tracks_dir="sample_data/Tracks_geo_wind",
        depression_file="sample_data/Frequency/Depression.csv",
        output_dir="SAI_exp3",
        save_csv=True,
        save_plot=True,
    )
    logger.info("--- Experiment 3 ---")
    logger.info("%s", config)

    calc = SAICalculator(config)
    calc.run()
    return calc


def run_custom_experiment(
    start_year_code: int,
    num_years: int,
    output_dir: str = "SAI_custom",
    tracks_dir: str = "sample_data/Tracks_geo_wind",
    depression_file: str = "sample_data/Frequency/Depression.csv",
    save_csv: bool = True,
    save_plot: bool = True,
) -> SAICalculator:
    """
    Run an experiment with fully customisable parameters.

    Parameters
    ----------
    start_year_code : int
        First year code (inclusive).
    num_years : int
        Number of years to process.
    output_dir : str
        Directory where output files will be saved.
    tracks_dir : str
        Path to the directory containing track CSV files.
    depression_file : str
        Path to Depression.csv.
    save_csv : bool
        If ``True``, also export SAI_mean as a CSV file.
    save_plot : bool
        If ``True``, generate and save a contour plot.

    Returns
    -------
    SAICalculator
        The calculator instance after ``run()`` has been called.

    Example
    -------
    >>> calc = run_custom_experiment(
    ...     start_year_code=220,
    ...     num_years=20,
    ...     output_dir="SAI_my_experiment",
    ... )
    """
    config = ExperimentConfig(
        start_year_code=start_year_code,
        num_years=num_years,
        tracks_dir=tracks_dir,
        depression_file=depression_file,
        output_dir=output_dir,
        save_csv=save_csv,
        save_plot=save_plot,
    )
    logger.info("--- Custom Experiment ---")
    logger.info("%s", config)

    calc = SAICalculator(config)
    calc.run()
    return calc


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logger.info("SAI Python – starting all experiments")

    # Run the three pre-defined experiments sequentially.
    # Comment out any you don't need.
    run_experiment1()
    run_experiment2()
    run_experiment3()

    logger.info("All experiments completed.")
