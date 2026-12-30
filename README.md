# Automated Analog Filter Synthesis Tool

A Python tool for designing analog filters with real-world commercial component values. Built as part of my EE coursework.

# Core Motivation 

I had an experiment in Network and Circuit Theory Lab and Projects (EE2173N/4) in my college IIEST Shibpur in year 2026 . I had an experiment titled "Study of Different Types of Passive Filter Circuits" in it we have to design constant-k or prototype T-section and π-section, Low Pass and High Pass filters and m-derived T-section and π-section, Low Pass and High Pass filters. During experiment i have faced the issue of the deviation.

## The Problem

Textbook filter design gives you exact component values like R = 12.345kΩ and C = 10nF. But you can't buy those - resistors and capacitors come in standard E24/E96 series values. This tool bridges that gap by:

1. Calculating ideal component values from your filter specs
2. Snapping them to the nearest commercial values (E24 or E96)
3. Showing you exactly how much performance you lose
4. Generating Bode plots (ideal vs real response)
5. Producing SPICE netlists for simulation

## Features

- **Filter Types**: Butterworth (maximally flat), Chebyshev Type I (equiripple passband), Chebyshev Type II (equiripple stopband)
- **Topology**: Sallen-Key lowpass with gain stage
- **Component Snapping**: E24 (5% tolerance) and E96 (1% tolerance) series
- **Visualization**: Bode plots showing magnitude and phase response
- **SPICE Output**: Netlists compatible with LTspice and Ngspice
- **GUI**: Desktop interface with Bode plot display and SPICE viewer

## Installation

### Prerequisites

- Python 3.8 or later
- pip

### Setup

```bash
# Clone the repository
git clone https://github.com/Saurya-co/analog-filter-synth.git
cd analog-filter-synth

# Install dependencies
pip install -r requirements.txt

# Install the package in development mode
pip install -e .
```

### Dependencies

- `numpy` - Numerical computing
- `matplotlib` - Plotting
- `click` - CLI argument parsing

## Usage

### Command Line

```bash
# Design a 2nd-order Butterworth filter at 1kHz
filter-synthesizer design -f 1000 -n 2

# Design a 4th-order Butterworth at 10kHz
filter-synthesizer design -f 10000 -n 4

# Chebyshev with 1dB ripple
filter-synthesizer design -f 1000 -n 4 -t chebyshev1 -r 1.0

# Custom output filename
filter-synthesizer design -f 5000 -n 2 -o my_filter
```

### Python API

```python
from filter_synthesizer.filter_design import FilterSpec, FilterType, calculate_filter
from filter_synthesizer.snapping import snap_design, print_deviation_report
from filter_synthesizer.bode import plot_bode_comparison
from filter_synthesizer.spice import save_spice_netlist

# Define filter spec
spec = FilterSpec(
    type=FilterType.BUTTERWORTH,
    fc=1000,        # 1kHz cutoff
    order=2,        # 2nd order (1 stage)
)

# Calculate ideal design
design = calculate_filter(spec, c_fixed=10e-9)

# Snap to commercial components
report = snap_design(design)
print_deviation_report(report)

# Generate plots and netlist
plot_bode_comparison(design, design, 1000)
save_spice_netlist(design)
```

### GUI (Graphical Interface)

```bash
# Launch the GUI
filter-synthesizer gui

# Or run directly
python -m filter_synthesizer gui
```

The GUI provides:
- Input fields for filter type, cutoff frequency, order, and capacitor value
- Real-time Bode plot display (magnitude and phase)
- Component values panel with ideal vs snapped comparison
- SPICE netlist viewer with copy/save functionality
- Save buttons for Bode plot (PNG) and SPICE netlist (.cir)

## How It Works

### Filter Design Pipeline

```
Target Specs (fc, order, type)
        ↓
    Poles (Butterworth/Chebyshev)
        ↓
    Biquad Sections (2nd-order stages)
        ↓
    Sallen-Key Circuit (R, C, K values)
        ↓
    Commercial Snapping (E24/E96)
        ↓
    Real Component Values
```

### Sallen-Key Topology

Each 2nd-order section uses the Sallen-Key lowpass configuration:

```
        R1          R2
Vin ───┤├───┬───┤├───┬─── Vout
               │           │
              C1          C2
               │           │
              GND         GND
               │
              ┌─┐
              │ │  Op-Amp (+)
    ┌─────────┤ ├─────────┐
    │         └─┘         │
    │                     │
    │    Rf               │
    ├────┤├─────── Vout   │
    │                     │
   Rg                    │
    │                     │
   GND                   │
```

The stage gain K = 1 + Rf/Rg sets the Q factor:
- For Butterworth (Q = 0.707): K = 1.586
- Rf/Rg = K - 1 = 0.586

### Design Equations

For Sallen-Key with equal R and equal C:

```
fc = 1 / (2π × R × C)
Q = 1 / (3 - K)
K = 3 - 1/Q          (required stage gain)
```

Where:
- fc = cutoff frequency (Hz)
- Q = quality factor
- K = stage gain (set by Rf and Rg)

## Example Output

### 2nd-Order Butterworth @ 1kHz

```
Ideal values:    R = 15.915 kΩ,  C = 10 nF,  K = 1.586
Snapped values:  R = 15.8 kΩ,   C = 10 nF,  K = 1.586
Gain resistors:  Rf = 5.86 kΩ,  Rg = 10 kΩ

Performance:
  fc: 1000 Hz → 1007 Hz  (+0.73%)
  Q:  0.707  → 0.707     (0.00%)
```

### Generated Files

- `bode_output.png` - Bode plot with ideal vs real response
- `filter_output.cir` - SPICE netlist for LTspice/Ngspice

## Project Structure

```
analog-filter-synth/
├── filter_synthesizer/           # Main package
│   ├── __init__.py              # Package exports
│   ├── __main__.py              # Entry point
│   ├── components.py            # E24/E96 series, snapping
│   ├── filter_design.py         # Filter math, poles, biquads
│   ├── snapping.py              # Commercial value snapping
│   ├── bode.py                  # Bode plot generation
│   ├── spice.py                 # SPICE netlist generator
│   ├── gui.py                   # Tkinter GUI interface
│   └── cli.py                   # Command-line interface
├── tests/                        # Unit tests
│   └── test_filter_synthesizer.py
├── examples/                     # Example outputs
│   └── README.md
├── pyproject.toml                # Package configuration
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## Theory

### Butterworth Filters

Butterworth filters have maximally flat magnitude response in the passband. The poles lie on a unit circle in the s-plane. For an nth-order filter, the poles are at:

```
s_k = exp(j × (π/2 + (2k+1)π/(2n)))    for k = 0, 1, ..., n-1
```

Only left-half plane poles are used (real part < 0) for stability.

### Chebyshev Type I Filters

Chebyshev I filters have equiripple in the passband and monotonic rolloff in the stopband. The poles lie on an ellipse in the s-plane, controlled by the ripple parameter ε:

```
ε = √(10^(ripple_dB/10) - 1)
```

Higher ripple gives sharper rolloff but more passband variation.

### Sallen-Key Topology

The Sallen-Key lowpass is a popular active filter topology because:
- Uses only one op-amp per 2nd-order section
- Equal component values simplify BOM
- Low output impedance (op-amp driven) allows cascading

The trade-off is that Q > 0.5 requires a gain stage (K > 1), which we implement with a non-inverting amplifier configuration.

## References

1. Lancaster, Don. *The Active Filter Cookbook*. Newnes, 1996.
2. Van Valkenburg, M.E. *Analog Filter Design*. Oxford University Press, 1982.
3. Sedra, Adel S., and Kenneth C. Smith. *Microelectronic Circuits*. Oxford University Press, 2014.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

## Author

Saurabh Singh
