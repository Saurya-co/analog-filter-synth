# analog-filter-synth

**Design analog filters with ideal or real commercial component values.**

A Python tool for Butterworth and Chebyshev filters that calculates ideal values, snaps them to E24/E96 parts, compares performance, and generates Bode plots and SPICE netlists.

## Features

- Butterworth and Chebyshev Type I/II filters
- Sallen-Key low-pass topology
- E24/E96 commercial component snapping
- Ideal vs real Bode plots
- SPICE netlists for LTspice and Ngspice
- CLI and desktop GUI

## Quick Start

Requires **Python 3.8+**.

```bash
git clone https://github.com/Saurya-co/analog-filter-synth.git
cd analog-filter-synth
python -m pip install -e .
```

## Usage

Design a 2nd-order Butterworth filter at 1 kHz:

```bash
filter-synthesizer design -f 1000 -n 2 -t butterworth
```

Launch the desktop GUI:

```bash
filter-synthesizer gui
```

Example outputs are available in [`examples/`](examples/).

## Stack

Python · NumPy · Matplotlib · Click · Tkinter

## License

[MIT License](LICENSE)
