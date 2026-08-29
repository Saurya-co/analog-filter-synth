# Analog Filter Synthesizer v1.0

## Quick Start

Double-click `FilterSynthesizer.exe` to launch the GUI.

## Features

- Design Butterworth and Chebyshev analog filters
- Snaps component values to E24/E96 commercial parts
- Generates Bode plots (magnitude & phase)
- Exports SPICE netlists for LTspice/Ngspice
- Shows ideal vs real performance comparison

## How to Use

1. Select filter type (Butterworth, Chebyshev I, or Chebyshev II)
2. Enter cutoff frequency (Hz)
3. Select filter order (2, 4, 6, or 8)
4. Select or type capacitor value (nF)
5. Click "Design Filter"
6. View component values, Bode plot, and SPICE netlist
7. Export as PNG or .cir file

## Keyboard Shortcuts

- `Enter` - Design filter
- `Ctrl+S` - Export SPICE netlist
- `Ctrl+Shift+S` - Export Bode plot

## Requirements

- Windows 10 or later
- No Python installation needed (standalone executable)

## Notes

- Capacitor field accepts both dropdown selection and manual input
- Default capacitor is 10nF (change in the dropdown or type custom value)
- Ripple field only affects Chebyshev filters
