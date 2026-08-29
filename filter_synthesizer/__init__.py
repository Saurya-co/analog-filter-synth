"""
filter_synthesizer - Automated Analog Filter Design Tool

This is my EE project for designing analog filters with real-world components.
The idea: textbook filter design gives you perfect component values, but you
can only buy standard E24/E96 resistors and capacitors. This tool bridges
that gap by calculating ideal values, snapping to commercial parts, and
showing you exactly how much performance you lose.

Supports:
    - Butterworth (maximally flat)
    - Chebyshev Type I (equiripple passband)
    - Chebyshev Type II (equiripple stopband)

Topology: Sallen-Key lowpass with gain stage

Author: Singh
Date: 2026
"""

# Version
__version__ = "0.1.0"

# --- Exports ---
# Components
from .components import (
    E24, E96,
    get_series,
    snap_value, snap_resistor, snap_capacitor,
    format_value,
    COMMON_CAP_DECADES, COMMON_RES_DECADES,
)

# Filter math
from .filter_design import (
    FilterType, FilterSpec, BiquadStage, FilterDesign,
    calculate_filter, butterworth_poles, chebyshev1_poles,
)

# Commercial snapping
from .snapping import (
    SnappedStage, DeviationReport,
    snap_design, print_deviation_report,
    analyze_sallen_key,
)

# Plotting
from .bode import (
    compute_tf_response, generate_bode_data,
    plot_bode, plot_bode_comparison,
)

# SPICE
from .spice import (
    SpiceOptions, generate_spice_netlist, save_spice_netlist,
)

# GUI (optional - requires tkinter)
try:
    from .gui import FilterGUI, launch_gui
except ImportError:
    pass

__all__ = [
    "E24", "E96", "get_series", "snap_value", "snap_resistor", "snap_capacitor",
    "format_value", "COMMON_CAP_DECADES", "COMMON_RES_DECADES",
    "FilterType", "FilterSpec", "BiquadStage", "FilterDesign",
    "calculate_filter", "butterworth_poles", "chebyshev1_poles",
    "SnappedStage", "DeviationReport", "snap_design", "print_deviation_report",
    "analyze_sallen_key",
    "compute_tf_response", "generate_bode_data", "plot_bode", "plot_bode_comparison",
    "SpiceOptions", "generate_spice_netlist", "save_spice_netlist",
    "launch_gui",
]
