"""
api/index.py
------------
Vercel Python serverless entrypoint exporting `handler` (BaseHTTPRequestHandler).
Exposes lightweight JSON endpoints backed by physics.py and microscope.py
while keeping app.py for local desktop Matplotlib execution.
"""

from http.server import BaseHTTPRequestHandler
import json
import os
import sys
from urllib.parse import parse_qs, urlparse

# Ensure project root is on sys.path so physics.py and microscope.py can be imported
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from microscope import DEFAULT_GRID_SIZE, generate_sample_surface
from physics import (
    calculate_momentum,
    calculate_wavelength,
    compare_particle_wavelengths,
    get_particle_info,
)


def handle_physics_query(query):
    """Compute ion momentum, de Broglie wavelength, and comparison dict."""
    particle = query.get("particle", ["He+"])[0]
    velocity = float(query.get("velocity", ["500000"])[0])
    info = get_particle_info(particle)
    momentum = calculate_momentum(info["mass"], velocity)
    wavelength = calculate_wavelength(info["mass"], velocity)
    return {
        "result_type": "SIMULATED",
        "particle": particle,
        "name": info["name"],
        "charge": info["charge"],
        "mass_kg": info["mass"],
        "velocity_m_s": velocity,
        "momentum_kg_m_s": momentum,
        "wavelength_m": wavelength,
        "comparison": compare_particle_wavelengths(velocity),
    }


def handle_sample_query(query):
    """Generate a 2D simulated sample surface array using microscope.py."""
    name = query.get("name", ["Silicon"])[0]
    grid_size = int(query.get("grid_size", [str(DEFAULT_GRID_SIZE)])[0])
    _, _, Z = generate_sample_surface(name, grid_size=grid_size)
    return {
        "result_type": "SIMULATED",
        "sample": name,
        "grid_size": grid_size,
        "z_min": float(Z.min()),
        "z_max": float(Z.max()),
        "z": Z.tolist(),
    }


class handler(BaseHTTPRequestHandler):
    """Vercel Python runtime HTTP handler."""

    def _send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        route = query.get("route", [""])[0]
        try:
            if route == "physics" or parsed.path.endswith("/physics"):
                self._send_json(200, handle_physics_query(query))
            elif route == "sample" or parsed.path.endswith("/sample"):
                self._send_json(200, handle_sample_query(query))
            else:
                self._send_json(200, {
                    "status": "ok",
                    "service": "QUANTUM VISION Python API",
                    "endpoints": ["/api/physics", "/api/sample"],
                })
        except (ValueError, KeyError) as exc:
            self._send_json(400, {"error": str(exc)})
