"""
app.py
------
Main application for QUANTUM VISION - Multi-Ion Microscopy Laboratory.

Provides an interactive, dark-navy scientific laboratory interface built with
NumPy and Matplotlib (2D plots, 3D surface, Sliders, Buttons, RadioButtons,
and FuncAnimation for live raster scanning).

All results and images displayed are SIMULATED for educational purposes.
"""

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button, RadioButtons, Slider
import numpy as np

from microscope import (
    DEFAULT_GRID_SIZE,
    SAMPLES,
    create_raster_coordinates,
    generate_sample_surface,
    initialize_scan_buffer,
    save_results_to_csv,
    step_scan,
)
from physics import (
    PARTICLES,
    THEORY_SECTIONS,
    calculate_momentum,
    calculate_wavelength,
    compare_particle_wavelengths,
    explain_relationship,
    generate_wavelength_curve,
    get_particle_info,
)

# ---------------------------------------------------------------------------
# Visual Theme Colors (Dark Navy Scientific Laboratory)
# ---------------------------------------------------------------------------
BG_DARK = "#070d1a"
PANEL_BG = "#0f1a2e"
BORDER_COLOR = "#1e3a5f"
CYAN = "#00e5ff"
BLUE = "#38bdf8"
PURPLE = "#a855f7"
TEXT_LIGHT = "#e2e8f0"
TEXT_MUTED = "#94a3b8"
BTN_BG = "#13233f"
BTN_HOVER = "#1d3557"

# Global matplotlib styling
plt.rcParams["figure.facecolor"] = BG_DARK
plt.rcParams["axes.facecolor"] = PANEL_BG
plt.rcParams["axes.edgecolor"] = BORDER_COLOR
plt.rcParams["text.color"] = TEXT_LIGHT
plt.rcParams["axes.labelcolor"] = TEXT_LIGHT
plt.rcParams["xtick.color"] = TEXT_MUTED
plt.rcParams["ytick.color"] = TEXT_MUTED
plt.rcParams["font.family"] = "sans-serif"


def style_axis(ax, title="", xlabel="", ylabel=""):
    """Apply consistent dark-navy laboratory styling to a Matplotlib axis."""
    ax.set_facecolor(PANEL_BG)
    for spine in ax.spines.values():
        spine.set_color(BORDER_COLOR)
        spine.set_linewidth(1.1)
    if title:
        ax.set_title(title, color=CYAN, fontsize=10, fontweight="bold", pad=8)
    if xlabel:
        ax.set_xlabel(xlabel, color=TEXT_LIGHT, fontsize=8.5)
    if ylabel:
        ax.set_ylabel(ylabel, color=TEXT_LIGHT, fontsize=8.5)
    ax.tick_params(colors=TEXT_MUTED, labelsize=8)


def style_radio_buttons(radio, active_color=CYAN):
    """Style Matplotlib RadioButtons for the dark navy theme."""
    radio.ax.set_facecolor(PANEL_BG)
    for spine in radio.ax.spines.values():
        spine.set_color(BORDER_COLOR)
    for lbl in radio.labels:
        lbl.set_color(TEXT_LIGHT)
        lbl.set_fontsize(8.5)
    try:
        radio.set_active_color(active_color)
    except AttributeError:
        pass


def style_button(btn, text_color=CYAN):
    """Style a Matplotlib Button for the dark navy theme."""
    btn.label.set_color(text_color)
    btn.label.set_fontsize(8.5)
    btn.label.set_fontweight("bold")
    for spine in btn.ax.spines.values():
        spine.set_color(BORDER_COLOR)


def main():
    """Initialize state, build the laboratory UI, and start the event loop."""
    particle_keys = list(PARTICLES.keys())

    # Shared application state stored in a simple Python dictionary
    state = {
        "particle": "He+",
        "sample": "Silicon",
        "velocity": 5.0e5,          # m/s
        "scan_speed": 12,           # pixels per animation frame
        "grid_size": DEFAULT_GRID_SIZE,
        "scanning": False,
        "paused": False,
        "complete": False,
        "current_step": 0,
        "last_row": 0,
        "last_col": 0,
        "progress": 0.0,
        "active_tab": "lab",        # 'lab', 'analysis', or 'results'
        "compare_a": "H+",
        "compare_b": "Ne+",
        "records": [],
        "status_msg": "READY — Select ion & sample, then click START SCAN.",
        "csv_msg": "",
    }

    # Generate initial sample surface and raster coordinates
    X, Y, Z = generate_sample_surface(state["sample"], state["grid_size"])
    state["X"] = X
    state["Y"] = Y
    state["Z"] = Z
    state["coords"] = create_raster_coordinates(state["grid_size"], state["grid_size"])
    state["scan_buffer"] = initialize_scan_buffer(state["grid_size"], state["grid_size"])

    # Create main figure window
    fig = plt.figure(figsize=(15.5, 9.0), facecolor=BG_DARK)
    try:
        fig.canvas.manager.set_window_title(
            "QUANTUM VISION — Multi-Ion Microscopy Laboratory (Simulated)"
        )
    except Exception:
        pass

    # -----------------------------------------------------------------------
    # Header Banner & Navigation Tabs (Always Visible)
    # -----------------------------------------------------------------------
    fig.text(
        0.02, 0.96,
        "QUANTUM VISION  |  MULTI-ION MICROSCOPY LABORATORY",
        fontsize=14.5, fontweight="bold", color=CYAN,
    )
    fig.text(
        0.02, 0.933,
        "Applied Physics Experiential Learning Project (2026–2027)   •   "
        "NOTE: All scans, images & measurements are SIMULATED results.",
        fontsize=8.8, color=TEXT_MUTED,
    )

    ax_tab_lab = fig.add_axes([0.56, 0.935, 0.135, 0.042])
    ax_tab_ana = fig.add_axes([0.705, 0.935, 0.145, 0.042])
    ax_tab_res = fig.add_axes([0.86, 0.935, 0.125, 0.042])

    btn_tab_lab = Button(ax_tab_lab, "1. LIVE LAB", color=BTN_BG, hovercolor=BTN_HOVER)
    btn_tab_ana = Button(ax_tab_ana, "2. ANALYSIS & 3D", color=BTN_BG, hovercolor=BTN_HOVER)
    btn_tab_res = Button(ax_tab_res, "3. RESULTS & THEORY", color=BTN_BG, hovercolor=BTN_HOVER)
    style_button(btn_tab_lab, CYAN)
    style_button(btn_tab_ana, BLUE)
    style_button(btn_tab_res, PURPLE)

    # =======================================================================
    # TAB 1: LIVE MICROSCOPE LABORATORY
    # =======================================================================
    lab_axes = []

    # Left Controls: Particle & Sample Selection
    ax_p_label = fig.add_axes([0.02, 0.875, 0.19, 0.03], facecolor=BG_DARK)
    ax_p_label.axis("off")
    ax_p_label.text(0.0, 0.2, "PARTICLE SELECTION (IONS)", color=CYAN, fontsize=9, fontweight="bold")
    lab_axes.append(ax_p_label)

    ax_particle = fig.add_axes([0.02, 0.68, 0.19, 0.19])
    radio_particle = RadioButtons(ax_particle, particle_keys, active=particle_keys.index(state["particle"]))
    style_radio_buttons(radio_particle, CYAN)
    lab_axes.append(ax_particle)

    ax_s_label = fig.add_axes([0.02, 0.635, 0.19, 0.03], facecolor=BG_DARK)
    ax_s_label.axis("off")
    ax_s_label.text(0.0, 0.2, "SAMPLE MATERIAL", color=BLUE, fontsize=9, fontweight="bold")
    lab_axes.append(ax_s_label)

    ax_sample = fig.add_axes([0.02, 0.47, 0.19, 0.16])
    radio_sample = RadioButtons(ax_sample, SAMPLES, active=SAMPLES.index(state["sample"]))
    style_radio_buttons(radio_sample, BLUE)
    lab_axes.append(ax_sample)

    # Sliders: Velocity and Scan Speed
    ax_vel_slider = fig.add_axes([0.02, 0.37, 0.19, 0.032], facecolor=PANEL_BG)
    slider_velocity = Slider(
        ax=ax_vel_slider,
        label="Velocity\n(m/s)",
        valmin=1.0e4,
        valmax=5.0e6,
        valinit=state["velocity"],
        color=CYAN,
    )
    slider_velocity.label.set_color(TEXT_LIGHT)
    slider_velocity.label.set_fontsize(8)
    slider_velocity.valtext.set_color(CYAN)
    slider_velocity.valtext.set_fontsize(8)
    slider_velocity.valtext.set_text(f"{state['velocity']:.2e}")
    lab_axes.append(ax_vel_slider)

    ax_spd_slider = fig.add_axes([0.02, 0.30, 0.19, 0.032], facecolor=PANEL_BG)
    slider_speed = Slider(
        ax=ax_spd_slider,
        label="Scan Speed\n(px/frame)",
        valmin=1,
        valmax=40,
        valinit=state["scan_speed"],
        valstep=1,
        color=PURPLE,
    )
    slider_speed.label.set_color(TEXT_LIGHT)
    slider_speed.label.set_fontsize(8)
    slider_speed.valtext.set_color(PURPLE)
    slider_speed.valtext.set_fontsize(8)
    lab_axes.append(ax_spd_slider)

    # Control Buttons: Start, Pause, Resume, Reset
    ax_btn_start = fig.add_axes([0.02, 0.205, 0.09, 0.048])
    ax_btn_pause = fig.add_axes([0.12, 0.205, 0.09, 0.048])
    ax_btn_resume = fig.add_axes([0.02, 0.145, 0.09, 0.048])
    ax_btn_reset = fig.add_axes([0.12, 0.145, 0.09, 0.048])

    btn_start = Button(ax_btn_start, "START SCAN", color=BTN_BG, hovercolor="#164e63")
    btn_pause = Button(ax_btn_pause, "PAUSE", color=BTN_BG, hovercolor=BTN_HOVER)
    btn_resume = Button(ax_btn_resume, "RESUME", color=BTN_BG, hovercolor="#164e63")
    btn_reset = Button(ax_btn_reset, "RESET", color=BTN_BG, hovercolor="#4c1d95")
    style_button(btn_start, "#22d3ee")
    style_button(btn_pause, "#fbbf24")
    style_button(btn_resume, "#34d399")
    style_button(btn_reset, "#f472b6")
    lab_axes.extend([ax_btn_start, ax_btn_pause, ax_btn_resume, ax_btn_reset])

    # Center: Main Virtual Microscope Scanning Display
    ax_scope = fig.add_axes([0.26, 0.22, 0.40, 0.66])
    style_axis(
        ax_scope,
        title=f"VIRTUAL ION MICROSCOPE [SIMULATED] — {state['sample']}",
        xlabel="X Position (nm)  [Columns]",
        ylabel="Y Position (nm)  [Rows]",
    )
    lab_axes.append(ax_scope)

    # Colormap where unscanned NaN pixels are dark navy-black
    scan_cmap = plt.get_cmap("viridis").copy()
    scan_cmap.set_bad(color="#050a14")

    vmin_init, vmax_init = float(np.min(Z)), float(np.max(Z))
    im_scope = ax_scope.imshow(
        state["scan_buffer"],
        cmap=scan_cmap,
        origin="upper",
        extent=[0, 10, 10, 0],
        vmin=vmin_init,
        vmax=vmax_init,
        interpolation="nearest",
    )
    cbar_scope = fig.colorbar(im_scope, ax=ax_scope, fraction=0.046, pad=0.03)
    cbar_scope.set_label("Simulated Height (nm)", color=TEXT_LIGHT, fontsize=8.5)
    cbar_scope.ax.tick_params(colors=TEXT_MUTED, labelsize=8)
    lab_axes.append(cbar_scope.ax)

    # Scanning beam crosshair & glowing indicator dot
    cross_v = ax_scope.axvline(0, color=CYAN, linestyle="--", linewidth=0.9, alpha=0.7)
    cross_h = ax_scope.axhline(0, color=CYAN, linestyle="--", linewidth=0.9, alpha=0.7)
    beam_dot, = ax_scope.plot([0], [0], marker="o", markersize=9, color=CYAN,
                              markeredgecolor="#ffffff", markeredgewidth=1.2)

    # Progress bar below the microscope
    ax_prog = fig.add_axes([0.26, 0.08, 0.40, 0.065])
    style_axis(ax_prog, title="SCAN PROGRESS", xlabel="", ylabel="")
    ax_prog.set_xlim(0, 100)
    ax_prog.set_ylim(0, 1)
    ax_prog.set_yticks([])
    ax_prog.set_xticks([0, 25, 50, 75, 100])
    prog_bar = ax_prog.barh([0.5], [0.0], height=0.55, color=CYAN, edgecolor=BLUE)[0]
    prog_text = ax_prog.text(50, 0.5, "0.0%  |  READY", ha="center", va="center",
                             color="#ffffff", fontsize=8.5, fontweight="bold")
    lab_axes.append(ax_prog)

    # Right Column Top: Live Physics & Scan Readout
    ax_readout = fig.add_axes([0.71, 0.50, 0.27, 0.38])
    style_axis(ax_readout, title="LIVE RESULTS & ION TELEMETRY [SIMULATED]")
    ax_readout.set_xticks([])
    ax_readout.set_yticks([])
    readout_text = ax_readout.text(
        0.05, 0.94, "", va="top", ha="left", fontsize=8.8,
        color=TEXT_LIGHT, family="monospace", linespacing=1.45,
    )
    lab_axes.append(ax_readout)

    # Right Column Bottom: Live Wavelength vs Velocity Mini-Graph
    ax_live_wv = fig.add_axes([0.71, 0.08, 0.27, 0.34])
    style_axis(
        ax_live_wv,
        title="LIVE de BROGLIE WAVELENGTH vs VELOCITY",
        xlabel="Velocity (m/s)",
        ylabel="Wavelength λ (m)",
    )
    ax_live_wv.set_xscale("log")
    ax_live_wv.set_yscale("log")
    live_curve, = ax_live_wv.plot([], [], color=BLUE, linewidth=2.0, label="λ = h / (mv)")
    live_point, = ax_live_wv.plot([], [], marker="o", markersize=8, color=CYAN,
                                  markeredgecolor="#ffffff", label="Current Ion")
    ax_live_wv.grid(True, which="both", linestyle=":", color=BORDER_COLOR, alpha=0.6)
    ax_live_wv.legend(loc="upper right", fontsize=7.5, facecolor=PANEL_BG, edgecolor=BORDER_COLOR)
    lab_axes.append(ax_live_wv)

    # =======================================================================
    # TAB 2: ANALYSIS & 3D SURFACE
    # =======================================================================
    ana_axes = []

    ax_ana_wv = fig.add_axes([0.06, 0.54, 0.40, 0.33])
    style_axis(
        ax_ana_wv,
        title="de BROGLIE WAVELENGTH vs. VELOCITY [SIMULATED]",
        xlabel="Particle Velocity v (m/s)",
        ylabel="de Broglie Wavelength λ (m)",
    )
    ana_axes.append(ax_ana_wv)

    ax_ana_cmp = fig.add_axes([0.55, 0.54, 0.41, 0.33])
    style_axis(
        ax_ana_cmp,
        title="ION WAVELENGTH COMPARISON AT CURRENT VELOCITY",
        xlabel="Ion Species",
        ylabel="de Broglie Wavelength λ (m)",
    )
    ana_axes.append(ax_ana_cmp)

    ax_ana_heat = fig.add_axes([0.06, 0.09, 0.40, 0.35])
    style_axis(
        ax_ana_heat,
        title="FINAL SAMPLE HEATMAP [SIMULATED]",
        xlabel="X Position (nm)",
        ylabel="Y Position (nm)",
    )
    ana_axes.append(ax_ana_heat)
    # Dedicated colorbar axis for analysis heatmap so redraws stay clean
    ax_ana_cbar = fig.add_axes([0.47, 0.09, 0.015, 0.35])
    style_axis(ax_ana_cbar)
    ana_axes.append(ax_ana_cbar)

    ax_ana_3d = fig.add_axes([0.54, 0.06, 0.43, 0.40], projection="3d")
    ax_ana_3d.set_facecolor(PANEL_BG)
    ana_axes.append(ax_ana_3d)

    # =======================================================================
    # TAB 3: EXPERIMENT RESULTS, TWO-PARTICLE COMPARISON & THEORY
    # =======================================================================
    res_axes = []

    ax_cmp_lbl_a = fig.add_axes([0.02, 0.85, 0.11, 0.03], facecolor=BG_DARK)
    ax_cmp_lbl_a.axis("off")
    ax_cmp_lbl_a.text(0.0, 0.2, "COMPARE ION A", color=CYAN, fontsize=8.5, fontweight="bold")
    res_axes.append(ax_cmp_lbl_a)

    ax_cmp_a = fig.add_axes([0.02, 0.67, 0.11, 0.175])
    radio_cmp_a = RadioButtons(ax_cmp_a, particle_keys, active=particle_keys.index(state["compare_a"]))
    style_radio_buttons(radio_cmp_a, CYAN)
    res_axes.append(ax_cmp_a)

    ax_cmp_lbl_b = fig.add_axes([0.145, 0.85, 0.11, 0.03], facecolor=BG_DARK)
    ax_cmp_lbl_b.axis("off")
    ax_cmp_lbl_b.text(0.0, 0.2, "COMPARE ION B", color=PURPLE, fontsize=8.5, fontweight="bold")
    res_axes.append(ax_cmp_lbl_b)

    ax_cmp_b = fig.add_axes([0.145, 0.67, 0.11, 0.175])
    radio_cmp_b = RadioButtons(ax_cmp_b, particle_keys, active=particle_keys.index(state["compare_b"]))
    style_radio_buttons(radio_cmp_b, PURPLE)
    res_axes.append(ax_cmp_b)

    ax_cmp_box = fig.add_axes([0.27, 0.67, 0.22, 0.21])
    style_axis(ax_cmp_box, title="TWO-ION COMPARISON (SAME VELOCITY)")
    ax_cmp_box.set_xticks([])
    ax_cmp_box.set_yticks([])
    cmp_text = ax_cmp_box.text(
        0.05, 0.92, "", va="top", ha="left", fontsize=8.2,
        color=TEXT_LIGHT, family="monospace", linespacing=1.4,
    )
    res_axes.append(ax_cmp_box)

    # Record & Save CSV buttons
    ax_btn_record = fig.add_axes([0.02, 0.59, 0.14, 0.048])
    ax_btn_csv = fig.add_axes([0.175, 0.59, 0.14, 0.048])
    btn_record = Button(ax_btn_record, "RECORD EXPERIMENT", color=BTN_BG, hovercolor="#164e63")
    btn_csv = Button(ax_btn_csv, "SAVE AS CSV", color=BTN_BG, hovercolor="#4c1d95")
    style_button(btn_record, CYAN)
    style_button(btn_csv, PURPLE)
    res_axes.extend([ax_btn_record, ax_btn_csv])

    # Observation Table
    ax_table = fig.add_axes([0.02, 0.07, 0.47, 0.49])
    style_axis(ax_table, title="OBSERVATION TABLE [SIMULATED RESULTS]")
    ax_table.set_xticks([])
    ax_table.set_yticks([])
    table_text = ax_table.text(
        0.03, 0.95, "", va="top", ha="left", fontsize=7.8,
        color=TEXT_LIGHT, family="monospace", linespacing=1.42,
    )
    res_axes.append(ax_table)

    # Educational Theory Panel
    ax_theory = fig.add_axes([0.52, 0.07, 0.46, 0.81])
    style_axis(ax_theory, title="EDUCATIONAL THEORY & LAB CONCEPTS (B.TECH 1ST YEAR)")
    ax_theory.set_xticks([])
    ax_theory.set_yticks([])
    theory_lines = []
    for heading, body in THEORY_SECTIONS:
        theory_lines.append(f"{heading}\n{body}\n")
    ax_theory.text(
        0.03, 0.97, "\n".join(theory_lines),
        va="top", ha="left", fontsize=8.0, color=TEXT_LIGHT,
        wrap=True, linespacing=1.32,
    )
    res_axes.append(ax_theory)

    # -----------------------------------------------------------------------
    # Helper Functions to Refresh Each Panel
    # -----------------------------------------------------------------------
    def grid_to_nm(row, col):
        """Convert (row, col) grid indices into physical (x, y) coordinates in nm."""
        n = state["grid_size"]
        x_nm = (col / max(n - 1, 1)) * 10.0
        y_nm = (row / max(n - 1, 1)) * 10.0
        return x_nm, y_nm

    def update_live_readout():
        """Update live physics calculations, telemetry text, and mini-graph."""
        p_key = state["particle"]
        info = get_particle_info(p_key)
        mass = info["mass"]
        vel = state["velocity"]
        momentum = calculate_momentum(mass, vel)
        wavelength = calculate_wavelength(mass, vel)
        x_nm, y_nm = grid_to_nm(state["last_row"], state["last_col"])

        readout_str = (
            f"Particle     : {info['name']}\n"
            f"Charge       : {info['charge']}\n"
            f"Mass (m)     : {mass:.4e} kg\n"
            f"Velocity (v) : {vel:.4e} m/s\n"
            f"Momentum (p) : {momentum:.4e} kg*m/s\n"
            f"Wavelength λ : {wavelength:.4e} m\n"
            f"Sample       : {state['sample']}\n"
            f"Resolution   : {state['grid_size']} x {state['grid_size']} px\n"
            f"Grid Coord   : (row={state['last_row']}, col={state['last_col']})\n"
            f"Position     : ({x_nm:.2f} nm, {y_nm:.2f} nm)\n"
            f"Progress     : {state['progress']:.1f}%\n"
            f"Note: λ = h/(mv) decreases as m or v rises."
        )
        readout_text.set_text(readout_str)

        # Update mini wavelength vs velocity curve
        v_arr, w_arr = generate_wavelength_curve(mass)
        live_curve.set_data(v_arr, w_arr)
        live_point.set_data([vel], [wavelength])
        ax_live_wv.set_xlim(1.0e4, 5.0e6)
        ax_live_wv.set_ylim(min(w_arr) * 0.7, max(w_arr) * 1.4)

    def update_analysis_tab():
        """Redraw the 4 scientific graphs on Tab 2."""
        p_key = state["particle"]
        info = get_particle_info(p_key)
        mass = info["mass"]
        vel = state["velocity"]
        wavelength = calculate_wavelength(mass, vel)

        # 1. Wavelength vs Velocity
        ax_ana_wv.cla()
        style_axis(
            ax_ana_wv,
            title=f"de BROGLIE WAVELENGTH vs. VELOCITY ({p_key}) [SIMULATED]",
            xlabel="Velocity v (m/s)",
            ylabel="de Broglie Wavelength λ (m)",
        )
        v_arr, w_arr = generate_wavelength_curve(mass)
        ax_ana_wv.loglog(v_arr, w_arr, color=BLUE, linewidth=2.2, label=f"{p_key}: λ = h/(mv)")
        ax_ana_wv.scatter([vel], [wavelength], color=CYAN, s=75, zorder=5,
                          edgecolor="#ffffff", label="Selected Velocity")
        ax_ana_wv.grid(True, which="both", linestyle=":", color=BORDER_COLOR, alpha=0.6)
        ax_ana_wv.legend(loc="upper right", fontsize=8, facecolor=PANEL_BG, edgecolor=BORDER_COLOR)

        # 2. Particle Comparison at Current Velocity
        ax_ana_cmp.cla()
        style_axis(
            ax_ana_cmp,
            title=f"ION WAVELENGTH COMPARISON AT v = {vel:.2e} m/s [SIMULATED]",
            xlabel="Ion Species",
            ylabel="de Broglie Wavelength λ (m)",
        )
        cmp_dict = compare_particle_wavelengths(vel)
        keys = list(cmp_dict.keys())
        vals = [cmp_dict[k] for k in keys]
        bar_colors = [CYAN if k == p_key else PURPLE for k in keys]
        bars = ax_ana_cmp.bar(keys, vals, color=bar_colors, edgecolor="#ffffff", linewidth=0.7)
        ax_ana_cmp.set_yscale("log")
        ax_ana_cmp.grid(True, axis="y", linestyle=":", color=BORDER_COLOR, alpha=0.6)
        for bar, val in zip(bars, vals):
            ax_ana_cmp.text(
                bar.get_x() + bar.get_width() / 2.0,
                val * 1.12,
                f"{val:.2e}",
                ha="center", va="bottom", fontsize=7.2, color=TEXT_LIGHT,
            )

        # 3. Final Sample Heatmap (shows scanned data if complete/partial, else full preview)
        ax_ana_heat.cla()
        style_axis(
            ax_ana_heat,
            title=f"SAMPLE HEATMAP: {state['sample']} [SIMULATED]",
            xlabel="X Position (nm)",
            ylabel="Y Position (nm)",
        )
        data_to_show = state["scan_buffer"] if state["progress"] > 0 else state["Z"]
        heat = ax_ana_heat.imshow(
            data_to_show,
            cmap=scan_cmap,
            origin="upper",
            extent=[0, 10, 10, 0],
            vmin=float(np.min(state["Z"])),
            vmax=float(np.max(state["Z"])),
        )
        ax_ana_cbar.cla()
        cbar_ana = fig.colorbar(heat, cax=ax_ana_cbar)
        cbar_ana.set_label("Simulated Height (nm)", color=TEXT_LIGHT, fontsize=8)
        cbar_ana.ax.tick_params(colors=TEXT_MUTED, labelsize=7.5)

        # 4. 3D Surface Visualization
        ax_ana_3d.cla()
        ax_ana_3d.set_facecolor(PANEL_BG)
        ax_ana_3d.plot_surface(
            state["X"], state["Y"], state["Z"],
            cmap="plasma", edgecolor="none", alpha=0.92, antialiased=True,
        )
        ax_ana_3d.set_title(
            f"3D SURFACE: {state['sample']} [SIMULATED]",
            color=CYAN, fontsize=10, fontweight="bold", pad=8,
        )
        ax_ana_3d.set_xlabel("X (nm)", color=TEXT_LIGHT, fontsize=8)
        ax_ana_3d.set_ylabel("Y (nm)", color=TEXT_LIGHT, fontsize=8)
        ax_ana_3d.set_zlabel("Height (nm)", color=TEXT_LIGHT, fontsize=8)
        ax_ana_3d.tick_params(colors=TEXT_MUTED, labelsize=7.5)

    def update_results_tab():
        """Update two-particle comparison and observation table on Tab 3."""
        vel = state["velocity"]
        info_a = get_particle_info(state["compare_a"])
        info_b = get_particle_info(state["compare_b"])
        lam_a = calculate_wavelength(info_a["mass"], vel)
        lam_b = calculate_wavelength(info_b["mass"], vel)
        ratio = lam_a / lam_b

        cmp_str = (
            f"Velocity: {vel:.2e} m/s\n\n"
            f"Ion A: {state['compare_a']} ({info_a['charge']})\n"
            f"  m = {info_a['mass']:.3e} kg\n"
            f"  λ = {lam_a:.3e} m\n\n"
            f"Ion B: {state['compare_b']} ({info_b['charge']})\n"
            f"  m = {info_b['mass']:.3e} kg\n"
            f"  λ = {lam_b:.3e} m\n\n"
            f"Ratio λ_A / λ_B = {ratio:.3f}"
        )
        cmp_text.set_text(cmp_str)

        header = (
            f"{'#':<3} {'Ion':<5} {'Mass (kg)':<11} {'Vel (m/s)':<11} "
            f"{'λ (m)':<11} {'Sample':<20} {'Grid'}\n"
            + "-" * 74
        )
        rows = [header]
        if not state["records"]:
            rows.append("No experiments recorded yet. Click 'RECORD EXPERIMENT' to log a run.")
        else:
            for idx, rec in enumerate(state["records"][-10:], start=1):
                rows.append(
                    f"{idx:<3} {rec['particle']:<5} {rec['mass_kg']:<11.3e} "
                    f"{rec['velocity_m_s']:<11.2e} {rec['wavelength_m']:<11.3e} "
                    f"{rec['material'][:19]:<20} {rec['resolution']}"
                )
        if state["csv_msg"]:
            rows.append(f"\n{state['csv_msg']}")
        table_text.set_text("\n".join(rows))

    def switch_tab(tab_name):
        """Show only the axes belonging to the selected tab."""
        state["active_tab"] = tab_name
        for ax in lab_axes:
            ax.set_visible(tab_name == "lab")
        for ax in ana_axes:
            ax.set_visible(tab_name == "analysis")
        for ax in res_axes:
            ax.set_visible(tab_name == "results")

        if tab_name == "analysis":
            update_analysis_tab()
        elif tab_name == "results":
            update_results_tab()
        fig.canvas.draw_idle()

    # -----------------------------------------------------------------------
    # Widget Event Callbacks
    # -----------------------------------------------------------------------
    def reset_scan(status="READY — Click START SCAN to begin."):
        """Reset scan buffer, coordinates, and progress indicators."""
        state["scanning"] = False
        state["paused"] = False
        state["complete"] = False
        state["current_step"] = 0
        state["last_row"] = 0
        state["last_col"] = 0
        state["progress"] = 0.0
        state["status_msg"] = status
        state["scan_buffer"] = initialize_scan_buffer(state["grid_size"], state["grid_size"])

        im_scope.set_data(state["scan_buffer"])
        im_scope.set_clim(float(np.min(state["Z"])), float(np.max(state["Z"])))
        ax_scope.set_title(
            f"VIRTUAL ION MICROSCOPE [SIMULATED] — {state['sample']}",
            color=CYAN, fontsize=10, fontweight="bold", pad=8,
        )
        cross_v.set_xdata([0, 0])
        cross_h.set_ydata([0, 0])
        beam_dot.set_data([0], [0])
        prog_bar.set_width(0.0)
        prog_text.set_text("0.0%  |  READY")
        update_live_readout()
        fig.canvas.draw_idle()

    def on_particle_change(label):
        state["particle"] = label
        update_live_readout()
        if state["active_tab"] == "analysis":
            update_analysis_tab()
        fig.canvas.draw_idle()

    def on_sample_change(label):
        state["sample"] = label
        X_new, Y_new, Z_new = generate_sample_surface(label, state["grid_size"])
        state["X"] = X_new
        state["Y"] = Y_new
        state["Z"] = Z_new
        reset_scan(status=f"Sample changed to {label}. Click START SCAN.")
        if state["active_tab"] == "analysis":
            update_analysis_tab()

    def on_velocity_change(val):
        state["velocity"] = float(val)
        slider_velocity.valtext.set_text(f"{val:.2e}")
        update_live_readout()
        if state["active_tab"] == "analysis":
            update_analysis_tab()
        elif state["active_tab"] == "results":
            update_results_tab()
        fig.canvas.draw_idle()

    def on_speed_change(val):
        state["scan_speed"] = int(val)

    def on_start(_event):
        if state["complete"]:
            reset_scan()
        state["scanning"] = True
        state["paused"] = False
        state["status_msg"] = "SCANNING"
        prog_text.set_text(f"{state['progress']:.1f}%  |  SCANNING ({state['particle']})")
        fig.canvas.draw_idle()

    def on_pause(_event):
        if state["scanning"]:
            state["paused"] = True
            state["status_msg"] = "PAUSED"
            prog_text.set_text(f"{state['progress']:.1f}%  |  PAUSED")
            fig.canvas.draw_idle()

    def on_resume(_event):
        if state["paused"] and not state["complete"]:
            state["paused"] = False
            state["scanning"] = True
            state["status_msg"] = "SCANNING"
            prog_text.set_text(f"{state['progress']:.1f}%  |  SCANNING ({state['particle']})")
            fig.canvas.draw_idle()

    def on_reset(_event):
        reset_scan()

    def on_cmp_a_change(label):
        state["compare_a"] = label
        update_results_tab()
        fig.canvas.draw_idle()

    def on_cmp_b_change(label):
        state["compare_b"] = label
        update_results_tab()
        fig.canvas.draw_idle()

    def on_record_experiment(_event):
        info = get_particle_info(state["particle"])
        mass = info["mass"]
        vel = state["velocity"]
        state["records"].append({
            "particle": state["particle"],
            "mass_kg": mass,
            "velocity_m_s": vel,
            "momentum_kg_m_s": calculate_momentum(mass, vel),
            "wavelength_m": calculate_wavelength(mass, vel),
            "material": state["sample"],
            "resolution": f"{state['grid_size']}x{state['grid_size']}",
        })
        state["csv_msg"] = f"Recorded run #{len(state['records'])} ({state['particle']} on {state['sample']})."
        update_results_tab()
        fig.canvas.draw_idle()

    def on_save_csv(_event):
        if not state["records"]:
            on_record_experiment(None)
        saved_path = save_results_to_csv(state["records"], "experiment_results.csv")
        state["csv_msg"] = f"Saved {len(state['records'])} simulated row(s) to {saved_path}"
        update_results_tab()
        fig.canvas.draw_idle()

    # Connect widget callbacks
    radio_particle.on_clicked(on_particle_change)
    radio_sample.on_clicked(on_sample_change)
    slider_velocity.on_changed(on_velocity_change)
    slider_speed.on_changed(on_speed_change)
    btn_start.on_clicked(on_start)
    btn_pause.on_clicked(on_pause)
    btn_resume.on_clicked(on_resume)
    btn_reset.on_clicked(on_reset)

    btn_tab_lab.on_clicked(lambda _e: switch_tab("lab"))
    btn_tab_ana.on_clicked(lambda _e: switch_tab("analysis"))
    btn_tab_res.on_clicked(lambda _e: switch_tab("results"))

    radio_cmp_a.on_clicked(on_cmp_a_change)
    radio_cmp_b.on_clicked(on_cmp_b_change)
    btn_record.on_clicked(on_record_experiment)
    btn_csv.on_clicked(on_save_csv)

    # -----------------------------------------------------------------------
    # Matplotlib Animation Loop (Raster Scanning)
    # -----------------------------------------------------------------------
    def animate(_frame):
        """Advance the raster scan when scanning is active and not paused."""
        if not state["scanning"] or state["paused"] or state["complete"]:
            return im_scope, cross_v, cross_h, beam_dot, prog_bar

        new_step, row, col, pct, done = step_scan(
            sample_data=state["Z"],
            scan_buffer=state["scan_buffer"],
            coordinates=state["coords"],
            current_step=state["current_step"],
            pixels_per_frame=state["scan_speed"],
        )
        state["current_step"] = new_step
        state["last_row"] = row
        state["last_col"] = col
        state["progress"] = pct

        # Update microscope heatmap and scanning beam indicator
        im_scope.set_data(state["scan_buffer"])
        x_nm, y_nm = grid_to_nm(row, col)
        cross_v.set_xdata([x_nm, x_nm])
        cross_h.set_ydata([y_nm, y_nm])
        beam_dot.set_data([x_nm], [y_nm])

        prog_bar.set_width(pct)
        if done:
            state["scanning"] = False
            state["complete"] = True
            state["status_msg"] = "SCAN COMPLETE"
            prog_text.set_text("100.0%  |  SCAN COMPLETE [SIMULATED]")
            print(explain_relationship(state["particle"], state["velocity"]))
        else:
            prog_text.set_text(f"{pct:.1f}%  |  SCANNING ({state['particle']})")

        update_live_readout()
        return im_scope, cross_v, cross_h, beam_dot, prog_bar

    # Keep animation reference alive in a local variable
    _anim = FuncAnimation(fig, animate, interval=40, blit=False, cache_frame_data=False)

    # Initialize UI on Tab 1 and show window
    update_live_readout()
    switch_tab("lab")
    plt.show()


if __name__ == "__main__":
    main()
