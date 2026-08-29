# Design Document

## Overview

This document describes the design decisions and technical details of the Automated Analog Filter Synthesis Tool.

## Problem Statement

Analog filter design involves two distinct phases:

1. **Theoretical Design**: Calculate ideal component values from filter specifications (cutoff frequency, order, type)
2. **Practical Implementation**: Use real commercial components that come in standard values (E24/E96 series)

The gap between these phases is typically handled by hand calculations or trial-and-error. This tool automates the process.

## Design Decisions

### 1. Sallen-Key Topology

**Decision**: Use Sallen-Key lowpass with gain stage for all filter sections.

**Rationale**:
- Single op-amp per 2nd-order section (simple, low cost)
- Equal component values simplify BOM (Bill of Materials)
- Low output impedance allows cascading without loading effects
- Well-documented in literature (Lancaster, Van Valkenburg)

**Trade-off**: Q > 0.5 requires gain stage (K > 1), but this is acceptable since we're already using op-amps.

**Alternative considered**: Multiple Feedback (MFB) topology
- MFB with equal caps limits Q to 0.333 (insufficient for Butterworth)
- MFB has inverted output (additional complexity)
- Sallen-Key chosen for simplicity

### 2. Equal R, Equal C Design

**Decision**: Use equal resistors and equal capacitors in each Sallen-Key stage.

**Rationale**:
- Simplifies component sourcing (buy multiple of the same part)
- Reduces BOM complexity
- Standard approach in most textbooks

**Mathematical basis**:
```
For Sallen-Key with R1=R2=R and C1=C2=C:
  fc = 1 / (2π × R × C)
  Q = 1 / (3 - K)
```

Where K is the stage gain set by feedback resistors.

### 3. Gain Stage Configuration

**Decision**: Use non-inverting amplifier configuration for gain stage.

**Rationale**:
- K = 1 + Rf/Rg (simple resistor ratio)
- High input impedance (doesn't load previous stage)
- Easy to calculate Rf and Rg values

**Example for Butterworth (Q=0.707)**:
```
K = 3 - 1/Q = 3 - 1/0.707 = 1.586
Rf/Rg = K - 1 = 0.586
Choose Rg = 10kΩ (arbitrary, reasonable value)
Rf = 0.586 × 10kΩ = 5.86kΩ → snap to 5.76kΩ (E96)
```

### 4. Component Snapping Strategy

**Decision**: Brute-force search through all standard values in all decades.

**Rationale**:
- Simple to implement
- Fast enough (E24 has 24 values × 9 decades = 216 candidates)
- Guarantees finding the closest match

**Algorithm**:
```python
for decade in decades:
    for base in series:
        candidate = base * decade
        error = abs(candidate - ideal) / ideal
        if error < best_error:
            best_error = error
            best_value = candidate
```

### 5. Filter Order Handling

**Decision**: Only support even filter orders.

**Rationale**:
- Even orders cascade nicely into 2nd-order sections
- Odd orders require 1st-order section (additional complexity)
- Most practical filters use even orders

**Future work**: Add 1st-order section support for odd orders.

## Implementation Details

### Pole Calculation

**Butterworth Poles**:
Poles lie on unit circle in left half-plane:
```
s_k = exp(j × (π/2 + (2k+1)π/(2n)))    for k = 0, 1, ..., n-1
```

Only left-half plane poles (real part < 0) are used.

**Chebyshev Type I Poles**:
Poles lie on ellipse controlled by ripple parameter ε:
```
ε = √(10^(ripple_dB/10) - 1)
```

Ellipse semi-axes:
```
a = sinh(asinh(1/ε) / n)
b = cosh(asinh(1/ε) / n)
```

Poles at:
```
s_k = -sin(θ_k) × a + j × cos(θ_k) × b
where θ_k = (2k+1)π/(2n)
```

### Transfer Function

For each Sallen-Key stage with equal R, equal C:
```
H(s) = K × w0² / (s² + (w0/Q)×s + w0²)
```

Where:
- w0 = 2π × fc (natural frequency)
- K = 3 - 1/Q (stage gain)

Total response is product of all stages (cascaded).

### Sallen-Key Analysis

From component values, actual fc and Q:
```
w0 = 1 / √(R1×R2×C1×C2)
Q = √(R1×R2×C1×C2) / (R1×C2 + R2×C1 + R1×C1×(1-K))
```

For equal R, equal C:
```
w0 = 1 / (R×C)
Q = 1 / (3 - K)
```

## Testing Strategy

### Unit Tests

1. **Component Tests**: Verify E24/E96 series and snapping
2. **Pole Tests**: Verify Butterworth pole calculation
3. **Biquad Tests**: Verify pole-to-biquad grouping
4. **Design Tests**: Verify Sallen-Key stage design
5. **Analysis Tests**: Verify fc/Q calculation from components
6. **Pipeline Tests**: Verify full design pipeline

### Verification

- Compare calculated fc with expected value (tolerance: ±1%)
- Compare calculated Q with expected value (tolerance: ±0.1%)
- Verify Bode plot shows correct rolloff (-20n dB/decade)
- Verify SPICE netlist runs in LTspice

## Limitations

1. **Even orders only**: Odd orders not supported
2. **Lowpass only**: Highpass, bandpass, notch not implemented
3. **Single-stage analysis**: Multi-stage interaction not modeled
4. **Ideal op-amps**: No bandwidth, slew rate, or noise modeling
5. **Chebyshev II**: Incomplete implementation (uses Chebyshev I poles)

## Future Work

1. Add 1st-order section for odd orders
2. Implement highpass, bandpass, and notch topologies
3. Add Bessel filter (maximally flat delay)
4. Model op-amp non-idealities (bandwidth, noise)
5. Add Monte Carlo analysis for component tolerance
6. Generate BOM (Bill of Materials) with cost estimate
7. Add interactive GUI (tkinter or web-based)

## References

1. Lancaster, Don. *The Active Filter Cookbook*. Newnes, 1996.
2. Van Valkenburg, M.E. *Analog Filter Design*. Oxford University Press, 1982.
3. Sedra, Adel S., and Kenneth C. Smith. *Microelectronic Circuits*. Oxford University Press, 2014.
4. Texas Instruments. "Active Filter Design Tools." Application Report SLOA024B, 2016.
