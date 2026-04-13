"""
visualizer.py
=============
Visualization utilities for SAI (Synoptic Activity Index) output.

This module provides contour plot generation for the SAI_mean field,
closely matching the MATLAB visualization code::

    [x, y] = meshgrid(lon, lat);
    contourf(x, y, mean(C1, 3)')
    colormap(autumn)
    colorbar

An optional shapefile overlay (India state boundaries) is supported when
``cartopy`` is available, mirroring the MATLAB ``mapshow`` call.
"""

import logging
import os
from typing import Optional

import numpy as np
import matplotlib
matplotlib.use("Agg")  # non-interactive backend for file output
import matplotlib.pyplot as plt

logger = logging.getLogger(__name__)


def plot_sai_mean(
    lon: np.ndarray,
    lat: np.ndarray,
    sai_mean: np.ndarray,
    output_path: str = "SAI_mean_plot.png",
    shapefile_path: Optional[str] = None,
    title: str = "Mean SAI",
    cmap: str = "autumn",
    levels: int = 10,
) -> None:
    """
    Generate a filled-contour map of the mean SAI field.

    The plot uses ``lon`` and ``lat`` as axes (matching the MATLAB
    ``meshgrid`` / ``contourf`` approach) and applies the ``autumn``
    colourmap with a colourbar.

    An optional shapefile path can be supplied to overlay administrative
    boundaries (e.g. India state boundaries).  Shapefile support requires
    ``cartopy`` and ``geopandas`` to be installed; if they are unavailable
    the overlay is silently skipped.

    Parameters
    ----------
    lon : numpy.ndarray
        1-D longitude array, shape (nlon,).
    lat : numpy.ndarray
        1-D latitude array, shape (nlat,).
    sai_mean : numpy.ndarray
        2-D mean SAI array, shape (nlon, nlat).  May contain NaN.
    output_path : str
        File path where the PNG will be saved.
    shapefile_path : str or None
        Optional path to a shapefile for boundary overlay.
    title : str
        Plot title.
    cmap : str
        Matplotlib colourmap name (default ``'autumn'``).
    levels : int
        Number of contour levels.
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # MATLAB: [x,y] = meshgrid(lon, lat)
    # MATLAB's contourf(x, y, mean(C1,3)') transposes the data so that
    # rows correspond to latitude and columns to longitude.
    x, y = np.meshgrid(lon, lat)          # both shape (nlat, nlon)
    z = sai_mean.T                         # (nlon, nlat) → (nlat, nlon)

    fig, ax = plt.subplots(figsize=(10, 7))

    # Filled contour plot
    cf = ax.contourf(x, y, z, levels=levels, cmap=cmap)
    plt.colorbar(cf, ax=ax, label="SAI")

    # Optional shapefile overlay
    if shapefile_path is not None:
        _overlay_shapefile(ax, shapefile_path)

    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title(title)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    logger.info("SAI_mean contour plot saved: %s", output_path)


def plot_sai_year(
    lon: np.ndarray,
    lat: np.ndarray,
    sai_3d: np.ndarray,
    year_index: int,
    output_path: str = "SAI_year_plot.png",
    shapefile_path: Optional[str] = None,
    title: Optional[str] = None,
    cmap: str = "autumn",
    levels: int = 10,
) -> None:
    """
    Generate a filled-contour map of SAI for a single year.

    Parameters
    ----------
    lon : numpy.ndarray
        1-D longitude array, shape (nlon,).
    lat : numpy.ndarray
        1-D latitude array, shape (nlat,).
    sai_3d : numpy.ndarray
        3-D SAI array, shape (nlon, nlat, ntime).
    year_index : int
        0-based index along the time axis.
    output_path : str
        File path where the PNG will be saved.
    shapefile_path : str or None
        Optional path to a shapefile for boundary overlay.
    title : str or None
        Plot title; defaults to ``'SAI – Year <year_index + 1>'``.
    cmap : str
        Matplotlib colourmap name.
    levels : int
        Number of contour levels.
    """
    if title is None:
        title = f"SAI – Year {year_index + 1}"

    sai_slice = sai_3d[:, :, year_index]   # (nlon, nlat)
    plot_sai_mean(
        lon=lon,
        lat=lat,
        sai_mean=sai_slice,
        output_path=output_path,
        shapefile_path=shapefile_path,
        title=title,
        cmap=cmap,
        levels=levels,
    )


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _overlay_shapefile(ax: plt.Axes, shapefile_path: str) -> None:
    """
    Attempt to overlay a shapefile onto *ax*.

    Tries ``geopandas`` first (simpler dependency); falls back to
    ``cartopy``/``matplotlib.patches``.  If neither is available, logs a
    warning and returns silently.
    """
    try:
        import geopandas as gpd  # pylint: disable=import-outside-toplevel
        gdf = gpd.read_file(shapefile_path)
        gdf.plot(ax=ax, facecolor="none", edgecolor="black", linewidth=0.5)
        return
    except ImportError:
        pass
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("geopandas overlay failed: %s", exc)
        return

    try:
        import cartopy.crs as ccrs  # pylint: disable=import-outside-toplevel
        import cartopy.io.shapereader as shpreader  # pylint: disable=import-outside-toplevel
        reader = shpreader.Reader(shapefile_path)
        for geom in reader.geometries():
            ax.add_geometries(
                [geom], ccrs.PlateCarree(), facecolor="none", edgecolor="black", linewidth=0.5
            )
    except ImportError:
        logger.warning(
            "Shapefile overlay requested but neither geopandas nor cartopy "
            "is installed.  Overlay skipped."
        )
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("cartopy overlay failed: %s", exc)
