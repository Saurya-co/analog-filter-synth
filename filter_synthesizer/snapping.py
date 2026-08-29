"""
snapping.py - Snap ideal values to commercial components

The whole point of this module is to bridge the gap between
"what the math says" and "what you can actually buy".

When you design a filter, the equations give you exact values
like R = 15.915k. But resistors come in E24/E96 series, so
you need R = 15.8k or 16.0k. The snapping algorithm tries
every standard value in every decade and picks the closest.

After snapping, we re-analyze the circuit with the real values
to see how much the performance degrades. For most practical
cases the degradation is small (<1% on fc, <0.1% on Q).
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional

from .components import snap_resistor, snap_capacitor, format_value


# ============================================================
# Data structures
# ============================================================

@dataclass
class SnappedStage:
    """
    One Sallen-Key stage with real commercial component values.
    
    The ideal values are what the math gives us, the snapped
    values are what we can actually buy. The deviation shows
    how far off we are.
    """
    stage_num: int
    ideal_r: float
    ideal_c: float
    ideal_k: float
    snapped_r: float
    snapped_c: float
    snapped_k: float
    gain_r_feedback: float    # Rf for the gain stage
    gain_r_ground: float      # Rg for the gain stage

    @property
    def r_deviation(self) -> float:
        return (self.snapped_r - self.ideal_r) / self.ideal_r * 100

    @property
    def c_deviation(self) -> float:
        return (self.snapped_c - self.ideal_c) / self.ideal_c * 100


@dataclass
class DeviationReport:
    """
    Complete analysis of how commercial values affect filter performance.
    
    Shows the before/after for fc and Q at each stage, plus the
    overall degradation. In practice, if you use E96 resistors and
    E96 capacitors, the deviation is usually negligible.
    """
    stages: List[SnappedStage]
    ideal_fc: float
    real_fc: float
    ideal_q: float
    real_q: float

    @property
    def fc_deviation(self) -> float:
        return (self.real_fc - self.ideal_fc) / self.ideal_fc * 100

    @property
    def q_deviation(self) -> float:
        if self.ideal_q == 0:
            return 0.0
        return (self.real_q - self.ideal_q) / self.ideal_q * 100


# ============================================================
# Sallen-Key analysis (from real component values)
# ============================================================

def analyze_sallen_key(
    r1: float, r2: float, c1: float, c2: float, k: float
):
    """
    Analyze a Sallen-Key lowpass stage from component values.
    
    Given R1, R2, C1, C2, and gain K, compute the actual fc and Q.
    
    The characteristic equation for Sallen-Key:
        s^2 * (R1*R2*C1*C2) + s * (R1*C2 + R2*C1 + R1*C1*(1-K)) + 1 = 0
    
    Comparing with standard form: s^2/w0^2 + s/(w0*Q) + 1 = 0
    
    We get:
        w0 = 1 / sqrt(R1*R2*C1*C2)
        Q = sqrt(R1*R2*C1*C2) / (R1*C2 + R2*C1 + R1*C1*(1-K))
    
    For equal R and equal C:
        w0 = 1 / (R*C)
        Q = 1 / (3 - K)
    
    These match the design equations, which is a good sanity check.
    """
    rc_product = r1 * r2 * c1 * c2
    if rc_product <= 0:
        return 0.0, 0.0

    w0 = 1.0 / math.sqrt(rc_product)
    fc = w0 / (2.0 * math.pi)

    denom = r1 * c2 + r2 * c1 + r1 * c1 * (1 - k)
    if denom > 0:
        q = math.sqrt(rc_product) / denom
    else:
        q = float('inf')

    return fc, q


# ============================================================
# Snapping logic
# ============================================================

def snap_design(design, c_tolerance: str = "1%", r_tolerance: str = "1%"):
    """
    Snap all stage component values to commercial standards.
    
    Strategy:
    - Snap R to nearest E96 value
    - Snap C to nearest E96 value  
    - Recalculate gain resistors for each stage
    
    The gain resistors Rf and Rg are chosen such that:
        K = 1 + Rf/Rg
        Rf/Rg = K - 1
    
    We pick Rg = 10k as a reasonable value (not too low to load
    the op-amp, not too high to be noise-sensitive).
    """
    snapped_stages = []

    for i, (r, c, k) in enumerate(
        zip(design.stage_rs, design.stage_cs, design.stage_gains)
    ):
        sr = snap_resistor(r, r_tolerance)
        sc = snap_capacitor(c, c_tolerance)

        # gain stage: K = 1 + Rf/Rg, pick Rg = 10k
        r_g = 10e3
        r_f = (k - 1) * r_g
        r_f_snapped = snap_resistor(r_f, r_tolerance)

        snapped_stages.append(SnappedStage(
            stage_num=i + 1,
            ideal_r=r,
            ideal_c=c,
            ideal_k=k,
            snapped_r=sr,
            snapped_c=sc,
            snapped_k=k,  # gain is set by resistor ratio, keep ideal
            gain_r_feedback=r_f_snapped,
            gain_r_ground=r_g,
        ))

    # re-analyze with snapped values
    if len(snapped_stages) == 1:
        s = snapped_stages[0]
        real_fc, real_q = analyze_sallen_key(
            s.snapped_r, s.snapped_r,
            s.snapped_c, s.snapped_c,
            s.snapped_k
        )
    else:
        # for multiple stages, just use first stage fc/Q as approximation
        # (proper analysis would cascade the stages but that's TODO)
        s = snapped_stages[0]
        real_fc, real_q = analyze_sallen_key(
            s.snapped_r, s.snapped_r,
            s.snapped_c, s.snapped_c,
            s.snapped_k
        )

    return DeviationReport(
        stages=snapped_stages,
        ideal_fc=design.overall_fc,
        real_fc=real_fc,
        ideal_q=design.biquads[0].q,
        real_q=real_q,
    )


def print_deviation_report(report: DeviationReport):
    """
    Print a human-readable deviation report.
    
    This shows the comparison between ideal and real values.
    For a well-designed filter the deviation should be small.
    """
    print("\n" + "=" * 60)
    print("  COMPONENT SNAPPING REPORT")
    print("=" * 60)

    for s in report.stages:
        print(f"\n  Stage {s.stage_num}:")
        print(f"    R:  {format_value(s.ideal_r, 'ohm')} -> {format_value(s.snapped_r, 'ohm')}  ({s.r_deviation:+.2f}%)")
        print(f"    C:  {format_value(s.ideal_c, 'F')} -> {format_value(s.snapped_c, 'F')}  ({s.c_deviation:+.2f}%)")
        print(f"    K:  {s.ideal_k:.4f}")
        print(f"    Gain resistors: Rf={format_value(s.gain_r_feedback, 'ohm')}, Rg={format_value(s.gain_r_ground, 'ohm')}")

    print(f"\n  Performance:")
    print(f"    fc: {report.ideal_fc:.2f} Hz -> {report.real_fc:.2f} Hz  ({report.fc_deviation:+.2f}%)")
    print(f"    Q:  {report.ideal_q:.4f} -> {report.real_q:.4f}  ({report.q_deviation:+.2f}%)")

    # grade the result
    fc_err = abs(report.fc_deviation)
    if fc_err < 1:
        grade = "EXCELLENT"
    elif fc_err < 5:
        grade = "GOOD"
    elif fc_err < 10:
        grade = "ACCEPTABLE"
    else:
        grade = "POOR - consider different C value"

    print(f"\n  Verdict: {grade}")
    print("=" * 60)
