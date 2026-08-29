# Release Notes

## v1.0.0 - Initial Release

**Date:** August 2026
**Author:**Saurabh Singh

---

### What is this?

A tool for designing analog filters with real-world commercial component values. It bridges the gap between textbook filter design (which gives you perfect values like R=12.345k) and what you can actually buy (E24/E96 standard resistors and capacitors).

### Features

- **Filter Types:** Butterworth (maximally flat) and Chebyshev Type I/II (equiripple)
- **Topology:** Sallen-Key lowpass with gain stage
- **Component Snapping:** Automatically finds nearest E24 (5%) or E96 (1%) standard values
- **Bode Plot:** Visual comparison of ideal vs real frequency response
- **SPICE Netlist:** Export directly to LTspice or Ngspice for simulation
- **GUI:** Desktop interface with real-time Bode plot display
- **CLI:** Command-line interface for scripting and automation

### What's New

- Full GUI with input fields, Bode plot, component values, and SPICE viewer
- Capacitor field supports both dropdown selection and manual input
- Export buttons with clear labels (Export Bode Plot, Export SPICE Netlist)
- Keyboard shortcuts (Enter to design, Ctrl+S to export)
- Tooltips on all input fields
- Standalone .exe for Windows (no Python installation required)

### Known Limitations

- Only even filter orders supported (2, 4, 6, 8)
- Lowpass only (highpass, bandpass, notch not implemented yet)
- Chebyshev Type II uses Chebyshev I poles (TODO: proper implementation)
- Single-stage analysis (multi-stage interaction not modeled)
- Ideal op-amp model (no bandwidth, slew rate, or noise)

### How to Use

**GUI:**
```
FilterSynthesizer.exe
```

**CLI:**
```bash
# Design a 2nd-order Butterworth at 1kHz
filter-synthesizer design -f 1000 -n 2

# Chebyshev with 1dB ripple
filter-synthesizer design -f 1000 -n 4 -t chebyshev1 -r 1.0

# Launch GUI from command line
filter-synthesizer gui
```

**Python API:**
```python
from filter_synthesizer import FilterSpec, FilterType, calculate_filter

spec = FilterSpec(type=FilterType.BUTTERWORTH, fc=1000, order=2)
design = calculate_filter(spec)
```

### Requirements

- Python 3.8+ (for source code)
- numpy, matplotlib, click
- tkinter (included with Python on Windows)
- Windows 10+ (for .exe)

### Example Output

```
2nd-Order Butterworth @ 1kHz
Ideal:    R = 15.915 kΩ,  C = 10 nF,  K = 1.586
Snapped:  R = 15.8 kΩ,    C = 10 nF,  K = 1.586
fc error: +0.73%  |  Q error: 0.00%
```

### Files

```
release/
├── FilterSynthesizer.exe   (39.5 MB - standalone, no Python needed)
└── README.txt
```

### Future Plans

- Odd filter orders (1st-order RC section)
- Highpass, bandpass, and notch topologies
- Bessel filter (maximally flat delay)
- Op-amp non-idealities (bandwidth, noise)
- Monte Carlo analysis for component tolerance
- BOM generation with cost estimate

---

### Building from Source

```bash
# Clone and install
git clone <repo-url>
cd "ee project 01"
pip install -e .

# Run tests
python -m pytest tests/ -v

# Build exe
pip install pyinstaller
python -m PyInstaller --onefile --name "FilterSynthesizer" --windowed --hidden-import filter_synthesizer --hidden-import filter_synthesizer.gui --hidden-import filter_synthesizer.cli --hidden-import filter_synthesizer.filter_design --hidden-import filter_synthesizer.components --hidden-import filter_synthesizer.snapping --hidden-import filter_synthesizer.bode --hidden-import filter_synthesizer.spice --collect-submodules filter_synthesizer run.py
```

### License

This project is for educational purposes.

### Acknowledgments

- Don Lancaster, "The Active Filter Cookbook" - for Sallen-Key design equations
- M.E. Van Valkenburg, "Analog Filter Design" - for Chebyshev pole formulas
- StackOverflow - for the tooltip implementation
