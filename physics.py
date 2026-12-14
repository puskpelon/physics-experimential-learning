"""
physics.py
----------
Contains physical constants, ion properties, and de Broglie wavelength
calculations for the QUANTUM VISION - Multi-Ion Microscopy Laboratory.

All functions use standard SI units:
- Mass (m): kilograms (kg)
- Velocity (v): meters per second (m/s)
- Momentum (p): kilogram-meters per second (kg*m/s)
- Wavelength (lambda): meters (m)
"""

import numpy as np

# Planck's constant in J*s (SI units)
PLANCK_CONSTANT = 6.62607015e-34

# Dictionary of supported ions with their mass (kg), charge (in elementary charge e),
# full name, and a brief scientific note.
PARTICLES = {
    "H+": {
        "name": "Hydrogen ion (H+)",
        "mass": 1.6726219e-27,
        "charge": "+1e",
        "note": "Lightest ion (single proton); gives the longest de Broglie wavelength.",
    },
    "He+": {
        "name": "Helium ion (He+)",
        "mass": 6.6464764e-27,
        "charge": "+1e",
        "note": "Standard ion used in Helium Ion Microscopy (HIM) for high resolution.",
    },
    "He2+": {
        "name": "Helium ion (He2+)",
        "mass": 6.6446572e-27,
        "charge": "+2e",
        "note": "Doubly ionized helium (alpha particle); experiences stronger electric acceleration.",
    },
    "Li+": {
        "name": "Lithium ion (Li+)",
        "mass": 1.1650347e-26,
        "charge": "+1e",
        "note": "Medium-light alkali ion used in focused ion beam research.",
    },
    "C+": {
        "name": "Carbon ion (C+)",
        "mass": 1.9926468e-26,
        "charge": "+1e",
        "note": "Heavier ion with shorter wavelength and higher momentum at equal speed.",
    },
    "Ne+": {
        "name": "Neon ion (Ne+)",
        "mass": 3.3509177e-26,
        "charge": "+1e",
        "note": "Heavy noble-gas ion; produces the shortest wavelength in this set.",
    },
}


def get_particle_info(particle_key):
    """Return the dictionary of properties for a given particle key (e.g. 'He+')."""
    if particle_key not in PARTICLES:
        raise ValueError(f"Unknown particle: {particle_key}")
    return PARTICLES[particle_key]


def calculate_momentum(mass, velocity):
    """
    Calculate linear momentum: p = m * v

    Parameters:
        mass (float): Particle mass in kg.
        velocity (float): Particle velocity in m/s.

    Returns:
        float: Momentum in kg*m/s.
    """
    if mass <= 0 or velocity <= 0:
        raise ValueError("Mass and velocity must be positive numbers.")
    return mass * velocity


def calculate_wavelength(mass, velocity):
    """
    Calculate de Broglie wavelength: lambda = h / (m * v)

    Parameters:
        mass (float): Particle mass in kg.
        velocity (float): Particle velocity in m/s.

    Returns:
        float: de Broglie wavelength in meters (m).
    """
    momentum = calculate_momentum(mass, velocity)
    return PLANCK_CONSTANT / momentum


def compare_particle_wavelengths(velocity):
    """
    Calculate and compare the de Broglie wavelength of every ion at a given velocity.

    Parameters:
        velocity (float): Velocity in m/s.

    Returns:
        dict: Mapping of particle_key -> wavelength (m).
    """
    comparison = {}
    for key, info in PARTICLES.items():
        comparison[key] = calculate_wavelength(info["mass"], velocity)
    return comparison


def generate_wavelength_curve(mass, v_min=1.0e4, v_max=5.0e6, num_points=200):
    """
    Generate arrays of velocities and corresponding de Broglie wavelengths
    for plotting the wavelength vs. velocity graph.

    Parameters:
        mass (float): Particle mass in kg.
        v_min (float): Minimum velocity in m/s.
        v_max (float): Maximum velocity in m/s.
        num_points (int): Number of sample points.

    Returns:
        tuple: (velocities_array, wavelengths_array)
    """
    velocities = np.linspace(v_min, v_max, num_points)
    wavelengths = PLANCK_CONSTANT / (mass * velocities)
    return velocities, wavelengths


def explain_relationship(particle_key, velocity):
    """
    Return a short, student-friendly explanation of the mass, velocity,
    and de Broglie wavelength relationship for the current settings.
    """
    info = get_particle_info(particle_key)
    mass = info["mass"]
    momentum = calculate_momentum(mass, velocity)
    wavelength = calculate_wavelength(mass, velocity)
    return (
        f"{info['name']} has mass m = {mass:.3e} kg. At v = {velocity:.3e} m/s, "
        f"its momentum is p = {momentum:.3e} kg*m/s and its de Broglie wavelength is "
        f"lambda = {wavelength:.3e} m. Because lambda = h / (m*v), increasing either "
        f"mass or velocity increases momentum and makes the wavelength shorter."
    )


# Educational theory sections written for first-year B.Tech CSE students
THEORY_SECTIONS = [
    (
        "1. What is de Broglie Wavelength?",
        "Proposed by Louis de Broglie in 1924, every moving particle has an associated "
        "matter wave with wavelength lambda = h / (m * v), where h = 6.626e-34 J*s is "
        "Planck's constant, m is mass, and v is velocity."
    ),
    (
        "2. What is Wave-Particle Duality?",
        "Matter and light behave as both particles and waves. Ions carry mass and charge "
        "like particles, yet when accelerated into a beam they exhibit wave properties "
        "(such as diffraction and resolution limits) governed by their de Broglie wavelength."
    ),
    (
        "3. What are Ions?",
        "An ion is an atom or molecule that has lost or gained electrons, giving it a net "
        "electric charge (e.g., H+, He+, He2+). Because ions are charged, electric and "
        "magnetic lenses can accelerate and focus them into a narrow microscopy beam."
    ),
    (
        "4. Why Does Wavelength Decrease as Velocity Increases?",
        "In lambda = h / (m * v), velocity v is in the denominator. Faster ions have larger "
        "momentum (p = m * v), so their wave oscillates more tightly in space, producing a "
        "shorter wavelength and finer theoretical imaging resolution."
    ),
    (
        "5. What is Raster Scanning?",
        "Raster scanning moves a focused beam point-by-point across a rectangular grid: "
        "row by row, from left to right (like reading lines of text). At each (row, col) "
        "coordinate, the detector records a value to build the image."
    ),
    (
        "6. How Does a 2D NumPy Array Represent a Surface?",
        "A 2D NumPy array of shape (rows, cols) stores a grid of numbers. Each cell "
        "surface[row, col] represents the simulated surface height or signal intensity (in nm) "
        "at that exact physical position on the sample."
    ),
    (
        "7. How Does Python Generate a Heatmap?",
        "Matplotlib's imshow() maps each numeric value in the 2D NumPy array to a color "
        "using a colormap (such as 'viridis' or 'plasma'). Higher values appear brighter, "
        "revealing surface peaks, valleys, and atomic-scale patterns."
    ),
]
