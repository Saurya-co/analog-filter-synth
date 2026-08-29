"""
components.py - Standard component values and snapping logic

The E-series (E24, E96) are the standard preferred values for resistors
and capacitors. E24 has 24 values per decade (5% tolerance), E96 has
96 values (1% tolerance). When you design a filter and calculate R=12.345k,
you can't buy that - you need to snap to the nearest E96 value (12.4k).

The snapping works by trying every standard value in every decade and
picking the closest match. It's brute force but there aren't that many
candidates so it's fast enough.
"""

import math


# ============================================================
# Standard component series
# ============================================================

# E24 series (5% tolerance) - 24 values per decade
E24 = [
    1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1
]

# E96 series (1% tolerance) - 96 values per decade
E96 = [
    1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30,
    1.33, 1.37, 1.40, 1.43, 1.47, 1.50, 1.54, 1.58, 1.62, 1.65, 1.69, 1.74,
    1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
    2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09,
    3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74, 3.83, 3.92, 4.02, 4.12,
    4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
    5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32,
    7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53, 9.76
]

# Standard capacitor decades (picofarads to microfarads)
# These are the "common" values you'll find in most labs
COMMON_CAP_DECADES = [1e-12, 10e-12, 100e-12, 1e-9, 10e-9, 100e-9, 1e-6, 10e-6, 100e-6]

# Standard resistor decades (ohms)
COMMON_RES_DECADES = [1, 10, 100, 1e3, 10e3, 100e3, 1e6, 10e6]


# ============================================================
# Snapping functions
# ============================================================

def get_series(tolerance: str) -> list:
    """
    Get component series by tolerance spec.
    
    Args:
        tolerance: "5%" or "e24" for E24, "1%" or "e96" for E96
    
    Returns:
        List of base values (1.0 to 9.1 for E24, 1.00 to 9.76 for E96)
    """
    tol = tolerance.lower().strip()
    if tol in ("5%", "e24", "j"):
        return E24
    elif tol in ("1%", "e96", "f"):
        return E96
    else:
        raise ValueError(f"Unknown tolerance: '{tolerance}'. Use '5%' (E24) or '1%' (E96)")


def snap_value(value: float, series: list, decades: list) -> float:
    """
    Find the nearest standard value.
    
    Brute force approach: try every series value in every decade,
    keep track of the best match (smallest relative error).
    
    TODO: could optimize with binary search on decades but
    the arrays are small enough that it doesn't matter.
    """
    if value <= 0:
        raise ValueError("Value must be positive")

    best_val = None
    best_error = float('inf')

    for decade in decades:
        for base in series:
            candidate = base * decade
            # relative error (percentage-ish)
            error = abs(candidate - value) / value
            if error < best_error:
                best_error = error
                best_val = candidate

    return best_val


def snap_resistor(value: float, tolerance: str = "1%") -> float:
    """Snap a resistor value to the nearest E24/E96 standard value."""
    series = get_series(tolerance)
    return snap_value(value, series, COMMON_RES_DECADES)


def snap_capacitor(value: float, tolerance: str = "1%") -> float:
    """Snap a capacitor value to the nearest E24/E96 standard value."""
    series = get_series(tolerance)
    return snap_value(value, series, COMMON_CAP_DECADES)


def format_value(value: float, unit: str = "") -> str:
    """
    Format a value with SI prefix for display.
    
    Examples:
        format_value(15000, "ohm") -> "15.0 kohm"
        format_value(10e-9, "F") -> "10.0 nF"
    """
    prefixes = [
        (1e9, "G"),
        (1e6, "M"),
        (1e3, "k"),
        (1, ""),
        (1e-3, "m"),
        (1e-6, "u"),
        (1e-9, "n"),
        (1e-12, "p"),
    ]
    for threshold, prefix in prefixes:
        if abs(value) >= threshold:
            return f"{value / threshold:.3g} {prefix}{unit}"
    return f"{value:.3g} {unit}"
