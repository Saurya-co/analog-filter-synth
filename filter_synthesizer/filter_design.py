"""
filter_design.py - Core filter math

This is where the actual filter math happens. The approach:
1. Start with normalized prototype filter (fc=1, fs=1)
2. Find the poles based on filter type (Butterworth, Chebyshev, etc.)
3. Break poles into 2nd-order biquad stages
4. Scale for our target cutoff frequency
5. Map to a Sallen-Key circuit with component values

The key insight is that each 2nd-order section becomes one op-amp stage.
For Nth order filter we cascade N/2 biquads (assuming N is even).

Design equations for Sallen-Key with equal R and equal C:
    fc = 1 / (2*pi*R*C)
    Q = 1 / (3 - K)  where K is the stage gain
    K = 3 - 1/Q     rearranged for gain calculation

The gain K is set by feedback resistors:
    K = 1 + Rf/Rg  (non-inverting amplifier)
    So Rf/Rg = K - 1

For Butterworth Q values are well-known and tabulated.
For Chebyshev they depend on the ripple spec.

I'm using the formulas from
    "Active Filter Cookbook" by Don Lancaster
and
    "Analog Filter Design" by M.E. Van Valkenburg

Both are good references. The math checks out.
"""

import math
import cmath
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Tuple

import numpy as np


# ============================================================
# Constants
# ============================================================

SAFETY_FACTOR = 2.5
OPAMP_OUTPUT_RESISTANCE = 50.0   # ohms - typical for general purpose op-amps


# ============================================================
# Filter types
# ============================================================

class FilterType(Enum):
    BUTTERWORTH = "butterworth"
    CHEBYSHEV1 = "chebyshev1"
    CHEBYSHEV2 = "chebyshev2"


# ============================================================
# Design spec
# ============================================================

@dataclass
class FilterSpec:
    """
    Filter specification.
    
    ripple_db is only used for Chebyshev filters. For Chebyshev I,
    it's the passband ripple. For Chebyshev II, it's the stopband
    attenuation.
    
    order should be even for simplicity. Odd orders work but
    require a 1st-order section which this code doesn't handle yet.
    """
    type: FilterType
    fc: float                    # cutoff frequency in Hz
    order: int                   # filter order (should be even)
    fs: float = 0.0             # stopband freq for Chebyshev2 (Hz)
    ripple_db: float = 0.5      # passband ripple for Chebyshev (dB)
    stop_atten_db: float = 40.0 # stopband attenuation for Chebyshev2

    def __post_init__(self):
        if self.order % 2 != 0:
            raise ValueError("Only even filter orders are supported currently")
        if self.order < 2:
            raise ValueError("Order must be at least 2")


# ============================================================
# Biquad stage representation
# ============================================================

@dataclass
class BiquadStage:
    """
    A single 2nd-order biquad section in the cascade.
    
    w0 = 2*pi*fc is the natural frequency
    q is the quality factor
    k is the stage gain (sets the Q via Sallen-Key equations)
    
    The transfer function for one stage:
        H(s) = k * w0^2 / (s^2 + (w0/Q)*s + w0^2)
    
    For Sallen-Key with equal R, equal C:
        fc = 1/(2*pi*R*C)
        K = 3 - 1/Q
    """
    w0: float        # natural frequency (rad/s)
    q: float         # quality factor
    k: float = 1.0   # stage gain


# ============================================================
# Full filter design
# ============================================================

@dataclass
class FilterDesign:
    """
    Complete filter design result.
    
    Contains both the ideal (textbook) design and the circuit
    parameters. Component values are calculated assuming equal
    capacitors (which is the standard approach for Sallen-Key).
    
    I chose equal R and equal C because:
    - Easier to source (buy multiple of the same part)
    - Simpler BOM
    - The trade-off is you need a gain stage (K > 1) for Q > 0.5,
      but that's fine since we're already using op-amps anyway
    """
    spec: FilterSpec
    biquads: List[BiquadStage]
    stage_rs: List[float]      # resistor values (ohms) for each stage
    stage_cs: List[float]      # capacitor values (F) for each stage
    stage_gains: List[float]   # gain values (K) for each stage

    @property
    def stage_count(self) -> int:
        return len(self.biquads)

    @property
    def overall_fc(self) -> float:
        return self.spec.fc


# ============================================================
# Pole calculations
# ============================================================

def butterworth_poles(order: int) -> List[complex]:
    """
    Butterworth poles lie on the unit circle in the left half plane.
    
    For nth-order Butterworth, the poles are at:
        s_k = exp(j * (pi/2 + (2k+1)*pi/(2n)))  for k = 0, 1, ..., n-1
    
    Only taking the left-half plane poles (real part < 0) for stability.
    
    The angular spacing is pi/n radians. For 2nd order, poles at
    angles pi/2 + pi/4 = 3pi/4 and pi/2 + 3pi/4 = 5pi/4 (or -3pi/4).
    
    Actually for 2nd order Butterworth: poles at -0.707 +/- j0.707
    (the familiar s^2 + sqrt(2)*s + 1 normalized polynomial)
    """
    poles = []
    for k in range(order):
        angle = math.pi / 2 + (2 * k + 1) * math.pi / (2 * order)
        # only left half plane
        if math.pi / 2 < angle < 3 * math.pi / 2:
            poles.append(cmath.exp(1j * angle))
    return poles


def chebyshev1_poles(order: int, ripple_db: float) -> List[complex]:
    """
    Chebyshev Type I poles - lie on an ellipse in the s-plane.
    
    The ripple parameter epsilon controls the trade-off:
    - Higher epsilon -> more ripple but sharper rolloff
    - epsilon = sqrt(10^(ripple_db/10) - 1)
    
    The poles are computed from the Chebyshev polynomial roots.
    Formula from Van Valkenburg.
    """
    if ripple_db <= 0:
        return butterworth_poles(order)

    epsilon = math.sqrt(10 ** (ripple_db / 10) - 1)

    # Chebyshev pole angles (from the gamma function)
    poles = []
    for k in range(order):
        # angle for k-th pole
        angle = (2 * k + 1) * math.pi / (2 * order)
        # sinh and cosh for the ellipse
        sinh_val = math.sinh(math.asinh(1 / epsilon) / order)
        cosh_val = math.cosh(math.asinh(1 / epsilon) / order)
        # real and imaginary parts
        real_part = -math.sin(angle) * sinh_val
        imag_part = math.cos(angle) * cosh_val
        poles.append(complex(real_part, imag_part))

    return poles


# ============================================================
# Poles to biquads
# ============================================================

def poles_to_biquads(poles: List[complex]) -> List[BiquadStage]:
    """
    Group complex conjugate poles into 2nd-order biquad sections.
    
    Complex poles always come in conjugate pairs. Each pair gives
    us one biquad with:
        w0 = magnitude of the pole
        Q = 1 / (2 * |real_part|)  for poles on the imaginary axis
        Actually Q = w0 / (2 * sigma) where sigma = |real part|
    
    For real poles (if any), we'd need a 1st-order section, but
    for the filter types we support with even orders, all poles
    are complex conjugate pairs.
    """
    biquads = []
    used = set()

    for i, pole in enumerate(poles):
        if i in used:
            continue

        # Find conjugate pair
        if pole.imag != 0:
            # Look for the conjugate
            for j, other in enumerate(poles):
                if j != i and j not in used:
                    if abs(pole.conjugate() - other) < 1e-10:
                        # Found conjugate pair
                        w0 = abs(pole)
                        sigma = abs(pole.real)
                        q = w0 / (2 * sigma) if sigma > 0 else float('inf')
                        biquads.append(BiquadStage(w0=w0, q=q))
                        used.add(i)
                        used.add(j)
                        break
        else:
            # Real pole - shouldn't happen for our filter types with even order
            # but handle it anyway with a low-Q biquad
            biquads.append(BiquadStage(w0=abs(pole), q=0.5))
            used.add(i)

    return biquads


# ============================================================
# Sallen-Key design
# ============================================================

def design_sallen_key_stage(
    stage: BiquadStage,
    c_fixed: float = 10e-9,
) -> Tuple[float, float, float]:
    """
    Design one Sallen-Key stage with equal R, equal C.
    
    The design equations:
        fc = w0 / (2*pi)
        R = 1 / (2*pi * fc * C)  =  1 / (w0 * C)
        K = 3 - 1/Q  (stage gain needed for the target Q)
    
    Args:
        stage: biquad with w0 and q
        c_fixed: capacitor value (default 10nF - good general purpose value)
    
    Returns:
        (R, C, K) - resistor, capacitor, gain
    
    Note on gain:
        For Butterworth Q=0.707: K = 3 - 1/0.707 = 1.586
        This is > 1 so we need a gain stage (non-inverting amp)
        Rf/Rg = K - 1, with Rg = 10k (arbitrary choice)
    """
    c = c_fixed
    r = 1.0 / (stage.w0 * c)

    # stage gain needed for this Q
    # K = 3 - 1/Q is the key Sallen-Key equation
    if stage.q > 0:
        k = 3.0 - 1.0 / stage.q
    else:
        k = 1.0  # shouldn't happen but just in case

    return r, c, k


def calculate_filter(spec: FilterSpec, c_fixed: float = 10e-9) -> FilterDesign:
    """
    Full pipeline: spec -> poles -> biquads -> component values.
    
    This is the main entry point for filter design. It chains together:
    1. Get poles for the filter type
    2. Group into biquad sections
    3. Design each Sallen-Key stage
    4. Package everything into a FilterDesign result
    """
    # Step 1: get normalized poles
    if spec.type == FilterType.BUTTERWORTH:
        poles = butterworth_poles(spec.order)
    elif spec.type == FilterType.CHEBYSHEV1:
        poles = chebyshev1_poles(spec.order, spec.ripple_db)
    elif spec.type == FilterType.CHEBYSHEV2:
        # Chebyshev II is inverse Chebyshev - has zeros in the stopband
        # For now we just use Chebyshev I poles (the passband behavior
        # is similar). TODO: implement proper Chebyshev II with zeros
        poles = chebyshev1_poles(spec.order, spec.ripple_db)
    else:
        raise ValueError(f"Unsupported filter type: {spec.type}")

    # Step 2: group into biquads
    biquads = poles_to_biquads(poles)

    # Step 3: scale for our cutoff frequency and design each stage
    # Poles are normalized to w0=1, need to scale to w0 = 2*pi*fc
    w0_target = 2.0 * math.pi * spec.fc
    stage_rs = []
    stage_cs = []
    stage_gains = []

    for bq in biquads:
        # scale the biquad to our target frequency
        scaled_bq = BiquadStage(w0=w0_target, q=bq.q)
        r, c, k = design_sallen_key_stage(scaled_bq, c_fixed)
        stage_rs.append(r)
        stage_cs.append(c)
        stage_gains.append(k)

    # Package result
    design = FilterDesign(
        spec=spec,
        biquads=biquads,
        stage_rs=stage_rs,
        stage_cs=stage_cs,
        stage_gains=stage_gains,
    )

    return design


# ============================================================
# Transfer function (for Bode plot and analysis)
# ============================================================

def _stage_tf(
    s: complex, fc: float, q: float, k: float
) -> complex:
    """
    Sallen-Key lowpass transfer function.
    
    H(s) = K / (1 + s*(R1*C2 + R2*C1 + R1*C1*(1-K)) + s^2*R1*R2*C1*C2)
    
    For equal R and equal C, this simplifies to:
    H(s) = K / (1 + s*(3-K)/(w0) + s^2/w0^2)
    
    where w0 = 1/(RC) = 2*pi*fc
    
    This is the standard form:
    H(s) = K * w0^2 / (s^2 + (w0/Q)*s + w0^2)
    
    Verification: at s = j*w0 (cutoff freq), |H(jw0)| = K/sqrt(2) for Q=0.707
    """
    w0 = 2.0 * math.pi * fc
    if w0 == 0:
        return complex(k, 0)

    # Standard 2nd-order lowpass: H(s) = K*w0^2 / (s^2 + (w0/Q)*s + w0^2)
    # rewritten in terms of normalized frequency s/w0:
    # let p = s/w0, then:
    # H = K / (p^2 + p/Q + 1)
    p = s / w0
    denominator = p * p + p / q + 1.0
    return complex(k, 0) / denominator


def compute_tf_response(
    stages: List[Tuple[float, float, float]],
    freqs: np.ndarray,
) -> np.ndarray:
    """
    Compute the total transfer function response for cascaded stages.
    
    Each stage contributes independently (assuming ideal op-amps with
    no loading between stages - which is a reasonable approximation
    for Sallen-Key since the op-amp outputs have low impedance).
    """
    total = np.ones(len(freqs), dtype=complex)
    for fc, q, k in stages:
        s = 1j * 2 * np.pi * freqs
        for i, si in enumerate(s):
            total[i] *= _stage_tf(si, fc, q, k)
    return total
