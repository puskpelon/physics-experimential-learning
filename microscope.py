"""
microscope.py
-------------
Handles virtual sample surface generation, raster scanning coordinates,
progressive scan simulation, and CSV export of simulated experiment results.

All surfaces are represented as 2D NumPy arrays of simulated height (in nm).
"""

import csv
from datetime import datetime
import numpy as np

# List of available sample materials
SAMPLES = [
    "Silicon",
    "Metallic surface",
    "Graphene-like surface",
    "Nanostructured surface",
]

# Default scan grid size (rows x cols)
DEFAULT_GRID_SIZE = 40


def generate_sample_surface(sample_name, grid_size=DEFAULT_GRID_SIZE):
    """
    Generate a 2D NumPy array representing a simulated material surface (height in nm).

    Parameters:
        sample_name (str): Name of the material sample.
        grid_size (int): Number of rows and columns in the square scan grid.

    Returns:
        tuple: (X, Y, Z) where X, Y are 2D coordinate grids (nm) and
               Z is the 2D surface height array (nm).
    """
    if sample_name not in SAMPLES:
        raise ValueError(f"Unknown sample: {sample_name}")

    # Physical scan area: 0 to 10 nanometers in both X and Y
    x = np.linspace(0.0, 10.0, grid_size)
    y = np.linspace(0.0, 10.0, grid_size)
    X, Y = np.meshgrid(x, y)

    # Fixed seed so each material has a reproducible, realistic micro-texture
    rng = np.random.default_rng(seed=42)
    micro_noise = 0.04 * rng.normal(0.0, 1.0, size=(grid_size, grid_size))

    if sample_name == "Silicon":
        # Crystalline atomic-row terraces + periodic silicon lattice peaks
        lattice = 0.45 * np.sin(2.2 * X) * np.cos(2.2 * Y)
        terrace = 0.35 * np.floor((X + 0.3 * Y) / 2.5)
        Z = 1.2 + lattice + terrace + micro_noise

    elif sample_name == "Metallic surface":
        # Smooth polished metal with grain boundaries and gentle rolling waves
        grain_1 = 0.50 * np.exp(-((X - 3.2) ** 2 + (Y - 6.5) ** 2) / 4.0)
        grain_2 = 0.40 * np.exp(-((X - 7.4) ** 2 + (Y - 3.0) ** 2) / 5.0)
        polish_waves = 0.20 * np.sin(0.9 * X + 0.6 * Y)
        Z = 1.0 + grain_1 + grain_2 + polish_waves + 0.5 * micro_noise

    elif sample_name == "Graphene-like surface":
        # Hexagonal honeycomb-like interference pattern formed by three wave vectors
        k = 2.6
        w1 = np.cos(k * X)
        w2 = np.cos(k * (-0.5 * X + (np.sqrt(3) / 2.0) * Y))
        w3 = np.cos(k * (-0.5 * X - (np.sqrt(3) / 2.0) * Y))
        honeycomb = 0.45 * (w1 + w2 + w3)
        Z = 1.5 + honeycomb + 0.4 * micro_noise

    else:
        # Nanostructured surface: array of nanoscale pillars/dots on a substrate
        Z = np.full((grid_size, grid_size), 0.5)
        centers = [
            (2.5, 2.5), (2.5, 7.5),
            (5.0, 5.0),
            (7.5, 2.5), (7.5, 7.5),
        ]
        for cx, cy in centers:
            Z += 1.6 * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / 0.85)
        Z += 0.25 * np.sin(3.0 * X) * np.sin(3.0 * Y) + micro_noise

    return X, Y, Z


def create_raster_coordinates(rows, cols):
    """
    Generate raster scanning coordinates using simple nested loops.
    Moves left-to-right across each row, from top row to bottom row.

    Parameters:
        rows (int): Number of rows in the scan grid.
        cols (int): Number of columns in the scan grid.

    Returns:
        list of tuple: Ordered list of (row, col) coordinates.
    """
    coordinates = []
    for row in range(rows):
        for col in range(cols):
            coordinates.append((row, col))
    return coordinates


def initialize_scan_buffer(rows, cols):
    """
    Create an empty 2D array filled with NaN to store progressively revealed pixels.
    Unscanned pixels remain NaN so they appear blank until the beam visits them.
    """
    return np.full((rows, cols), np.nan)


def step_scan(sample_data, scan_buffer, coordinates, current_step, pixels_per_frame=1):
    """
    Advance the virtual microscope scan by `pixels_per_frame` steps.
    Reveals actual pixels from `sample_data` into `scan_buffer`.

    Parameters:
        sample_data (ndarray): Full 2D simulated sample array.
        scan_buffer (ndarray): 2D array holding pixels scanned so far.
        coordinates (list): List of (row, col) raster coordinates.
        current_step (int): Current index in `coordinates`.
        pixels_per_frame (int): How many pixels to scan in this update.

    Returns:
        tuple: (new_step, last_row, last_col, progress_percent, is_complete)
    """
    total_pixels = len(coordinates)
    if total_pixels == 0:
        return 0, 0, 0, 100.0, True

    end_step = min(current_step + pixels_per_frame, total_pixels)
    last_row, last_col = coordinates[min(current_step, total_pixels - 1)]

    # Reveal each pixel visited in this step
    for idx in range(current_step, end_step):
        r, c = coordinates[idx]
        scan_buffer[r, c] = sample_data[r, c]
        last_row, last_col = r, c

    progress_percent = (end_step / total_pixels) * 100.0
    is_complete = end_step >= total_pixels
    return end_step, last_row, last_col, progress_percent, is_complete


def save_results_to_csv(records, filepath="experiment_results.csv"):
    """
    Save the observation table of simulated experiment results to a CSV file.

    Parameters:
        records (list of dict): Each dict has particle, mass_kg, velocity_m_s,
                                momentum_kg_m_s, wavelength_m, material, resolution.
        filepath (str): Output CSV file path.

    Returns:
        str: Path of the saved CSV file.
    """
    fieldnames = [
        "timestamp",
        "result_type",
        "particle",
        "mass_kg",
        "velocity_m_s",
        "momentum_kg_m_s",
        "wavelength_m",
        "material",
        "resolution",
    ]
    with open(filepath, mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in records:
            row_copy = dict(row)
            row_copy.setdefault("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            row_copy.setdefault("result_type", "SIMULATED")
            writer.writerow(row_copy)
    return filepath
