"""
example_experiments.py
======================
Additional pre-configured experiment examples for the SAI calculation.

These examples show how to run experiments with different year ranges,
custom data directories, and optional outputs (CSV / plots).

Run this script directly:

    python example_experiments.py

Or import individual experiment functions as needed:

    from example_experiments import run_control_experiment
    calc = run_control_experiment()
"""

import logging
import sys

from config import ExperimentConfig
from sai_calculator import SAICalculator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s – %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pre-configured experiments
# ---------------------------------------------------------------------------


def run_control_experiment() -> SAICalculator:
    """
    Control experiment: Years 180–209 (30 years).

    Exact MATLAB equivalent:  ``for i = 180:209``
    """
    config = ExperimentConfig(
        start_year_code=180,
        num_years=30,
        output_dir="SAI_control",
    )
    logger.info("Running control experiment: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


def run_early_period() -> SAICalculator:
    """
    Early-period experiment: Years 150–179 (30 years).

    Useful for comparing against a later period to detect trends.
    """
    config = ExperimentConfig(
        start_year_code=150,
        num_years=30,
        output_dir="SAI_early",
    )
    logger.info("Running early-period experiment: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


def run_late_period() -> SAICalculator:
    """
    Late-period experiment: Years 210–239 (30 years).

    Useful for comparing against an earlier period to detect trends.
    """
    config = ExperimentConfig(
        start_year_code=210,
        num_years=30,
        output_dir="SAI_late",
    )
    logger.info("Running late-period experiment: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


def run_short_experiment() -> SAICalculator:
    """
    Short experiment: Years 180–194 (15 years).

    Demonstrates that the code works for any valid number of years.
    """
    config = ExperimentConfig(
        start_year_code=180,
        num_years=15,
        output_dir="SAI_short",
    )
    logger.info("Running short experiment: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


def run_extended_experiment() -> SAICalculator:
    """
    Extended experiment: Years 160–209 (50 years).

    Demonstrates a longer time period spanning multiple decades.
    """
    config = ExperimentConfig(
        start_year_code=160,
        num_years=50,
        output_dir="SAI_extended",
    )
    logger.info("Running extended experiment: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


def run_custom_weighting_experiment() -> SAICalculator:
    """
    Custom weighting experiment using modified intensity thresholds.

    This shows how to override the default LPS weighting factors.
    For example, if a study uses different centroid values for the
    wind-speed bins, pass them via ``weighting_factors``.
    """
    config = ExperimentConfig(
        start_year_code=180,
        num_years=30,
        output_dir="SAI_custom_weights",
        weighting_factors={1: 4.0, 2: 10.5, 3: 19.0},
    )
    logger.info("Running custom-weighting experiment: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


def run_with_plot_and_csv() -> SAICalculator:
    """
    Experiment 1 with both CSV export and contour-plot output enabled.
    """
    config = ExperimentConfig(
        start_year_code=180,
        num_years=30,
        output_dir="SAI_with_outputs",
        save_csv=True,
        save_plot=True,
    )
    logger.info("Running experiment with plot + CSV: %s", config)
    calc = SAICalculator(config)
    calc.run()
    return calc


# ---------------------------------------------------------------------------
# Summary helper
# ---------------------------------------------------------------------------

def print_experiment_summary(calc: SAICalculator) -> None:
    """
    Print a short summary of a completed experiment.

    Parameters
    ----------
    calc : SAICalculator
        A calculator instance for which ``run()`` has already been called.
    """
    import numpy as np  # pylint: disable=import-outside-toplevel

    cfg = calc.config
    mean = calc.sai_mean
    print(f"\n{'='*50}")
    print(f"Experiment: {cfg}")
    if mean is not None:
        valid = mean[~np.isnan(mean)]
        print(f"  Grid size : {calc.nlon} × {calc.nlat}")
        print(f"  Years     : {cfg.num_years}")
        summary = (
            f"min={valid.min():.3f}, "
            f"max={valid.max():.3f}, "
            f"mean={valid.mean():.3f}  (valid cells={valid.size})"
        )
        print(f"  SAI_mean  : {summary}")
    print(f"  Output    : {cfg.output_dir}/SAI_with_year.nc")
    print("="*50)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logger.info("=== Running example experiments ===")

    # Run the control experiment and print its summary
    calc_ctrl = run_control_experiment()
    print_experiment_summary(calc_ctrl)

    logger.info("=== Example experiments completed ===")
