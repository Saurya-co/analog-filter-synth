"""
bode.py - Bode plot generation

The Bode plot is the bread and butter of filter analysis.
Magnitude response (dB vs frequency) and phase response
(degrees vs frequency) on log scales.

I'm using matplotlib for the plotting. It's a bit heavyweight
but it's what everyone uses and it produces nice output.

The frequency range is usually from 0.1*fc to 10*fc to show
the rolloff clearly. I auto-adjust the range based on the
filter order since higher-order filters have steeper rolloff.

Phase plot is important too - for a 2nd-order section the phase
goes from 0 to -180 degrees. Each additional 2nd-order section
adds another -180 degrees.
"""

import math
import numpy as np
import matplotlib.pyplot as plt

from .filter_design import FilterDesign, _stage_tf


# ============================================================
# Response computation
# ============================================================

def compute_tf_response(
    stages, freqs: np.ndarray
) -> np.ndarray:
    """
    Compute total transfer function response for cascaded stages.
    
    Each stage contributes independently. The total response is the
    product of all individual stage responses. This is valid because
    Sallen-Key stages have low output impedance (op-amp driven)
    so there's no loading between stages.
    """
    total = np.ones(len(freqs), dtype=complex)
    for fc, q, k in stages:
        s = 1j * 2 * np.pi * freqs
        for i, si in enumerate(s):
            total[i] *= _stage_tf(si, fc, q, k)
    return total


def generate_bode_data(design: FilterDesign, decades: float = 2.0):
    """
    Generate frequency, magnitude (dB), and phase (degrees) arrays.
    
    The frequency range is centered on fc and spans 'decades' decades
    above and below. Default 2 decades gives 0.01*fc to 100*fc which
    is usually enough to see the rolloff clearly.
    """
    fc = design.overall_fc
    f_min = fc / (10 ** decades)
    f_max = fc * (10 ** decades)
    freqs = np.logspace(np.log10(f_min), np.log10(f_max), 1000)

    stages = list(zip(design.stage_rs, design.stage_cs, design.stage_gains))
    tf = compute_tf_response(stages, freqs)

    mag_db = 20 * np.log10(np.abs(tf) + 1e-20)
    phase_deg = np.degrees(np.angle(tf))

    return freqs, mag_db, phase_deg


# ============================================================
# Plotting
# ============================================================

def plot_bode(
    freqs: np.ndarray,
    mag_db: np.ndarray,
    phase_deg: np.ndarray,
    fc: float,
    title: str = "Bode Plot",
    save_path: str = "bode_output.png",
):
    """
    Create a nice Bode plot with magnitude and phase.
    
    Features:
    - Log frequency axis
    - -3dB reference line at cutoff
    - fc marker on the plot
    - Magnitude in dB, phase in degrees
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7))
    fig.suptitle(title, fontsize=14, fontweight='bold')

    # --- Magnitude plot ---
    ax1.semilogx(freqs, mag_db, 'b-', linewidth=2, label='Magnitude')
    ax1.axhline(y=-3, color='r', linestyle='--', alpha=0.7, label='-3 dB')
    ax1.axvline(x=fc, color='g', linestyle='--', alpha=0.7, label=f'fc = {fc:.0f} Hz')
    ax1.set_ylabel('Magnitude (dB)')
    ax1.set_title('Magnitude Response')
    ax1.grid(True, which='both', alpha=0.3)
    ax1.legend()
    # set reasonable y limits
    y_min = min(mag_db.min(), -20) - 5
    y_max = max(mag_db.max(), 5) + 5
    ax1.set_ylim([y_min, y_max])

    # --- Phase plot ---
    ax2.semilogx(freqs, phase_deg, 'b-', linewidth=2, label='Phase')
    ax2.axvline(x=fc, color='g', linestyle='--', alpha=0.7, label=f'fc = {fc:.0f} Hz')
    ax2.set_xlabel('Frequency (Hz)')
    ax2.set_ylabel('Phase (degrees)')
    ax2.set_title('Phase Response')
    ax2.grid(True, which='both', alpha=0.3)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Bode plot saved to: {save_path}")


def plot_bode_comparison(
    design_ideal,
    design_real,
    fc: float,
    title: str = "Ideal vs Real Filter Response",
    save_path: str = "bode_output.png",
):
    """
    Plot ideal (textbook) vs real (snapped components) response.
    
    The blue line is the ideal design, the red dashed line is
    what you actually get with commercial components. The overlap
    should be very close for a well-designed filter.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7))
    fig.suptitle(title, fontsize=14, fontweight='bold')

    # generate data for both
    freqs_ideal, mag_ideal, phase_ideal = generate_bode_data(design_ideal)
    freqs_real, mag_real, phase_real = generate_bode_data(design_real)

    # --- Magnitude ---
    ax1.semilogx(freqs_ideal, mag_ideal, 'b-', linewidth=2, label='Ideal')
    ax1.semilogx(freqs_real, mag_real, 'r--', linewidth=2, label='Real (snapped)')
    ax1.axhline(y=-3, color='gray', linestyle=':', alpha=0.5)
    ax1.axvline(x=fc, color='g', linestyle='--', alpha=0.5)
    ax1.set_ylabel('Magnitude (dB)')
    ax1.set_title('Magnitude Response')
    ax1.grid(True, which='both', alpha=0.3)
    ax1.legend()
    y_min = min(mag_ideal.min(), mag_real.min(), -20) - 5
    y_max = max(mag_ideal.max(), mag_real.max(), 5) + 5
    ax1.set_ylim([y_min, y_max])

    # --- Phase ---
    ax2.semilogx(freqs_ideal, phase_ideal, 'b-', linewidth=2, label='Ideal')
    ax2.semilogx(freqs_real, phase_real, 'r--', linewidth=2, label='Real (snapped)')
    ax2.axvline(x=fc, color='g', linestyle='--', alpha=0.5)
    ax2.set_xlabel('Frequency (Hz)')
    ax2.set_ylabel('Phase (degrees)')
    ax2.set_title('Phase Response')
    ax2.grid(True, which='both', alpha=0.3)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Comparison plot saved to: {save_path}")
