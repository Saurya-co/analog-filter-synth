"""
cli.py - Command-line interface

This is the main entry point for the filter synthesizer tool.
Uses Click for argument parsing because it's cleaner than argparse.

Usage:
    python -m filter_synthesizer design -f 1000 -n 2 -t butterworth
    python -m filter_synthesizer design -f 10000 -n 4 -t chebyshev1 -r 1.0

Or if installed as a package:
    filter-synthesizer design -f 1000 -n 2
"""

import click
import sys
import os

# add parent directory to path so we can import the package
# when running directly (not installed)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from filter_synthesizer.filter_design import (
    FilterType, FilterSpec, calculate_filter
)
from filter_synthesizer.snapping import snap_design, print_deviation_report
from filter_synthesizer.bode import plot_bode_comparison, plot_bode, generate_bode_data
from filter_synthesizer.spice import save_spice_netlist


# ============================================================
# CLI commands
# ============================================================

@click.group()
@click.version_option(version="0.1.0", prog_name="filter-synthesizer")
def cli():
    """
    Automated Analog Filter Synthesis Tool

    Design analog filters with real commercial component values.
    Supports Butterworth and Chebyshev filter types using
    Sallen-Key topology with gain stage.
    """
    pass


@cli.command()
@click.option('-f', '--frequency', required=True, type=float,
              help='Cutoff frequency in Hz')
@click.option('-n', '--order', required=True, type=int,
              help='Filter order (must be even)')
@click.option('-t', '--type', 'filter_type', default='butterworth',
              type=click.Choice(['butterworth', 'chebyshev1', 'chebyshev2'],
                                case_sensitive=False),
              help='Filter type (default: butterworth)')
@click.option('-r', '--ripple', default=0.5, type=float,
              help='Ripple in dB for Chebyshev filters (default: 0.5)')
@click.option('-c', '--capacitor', default=10e-9, type=float,
              help='Capacitor value in Farads (default: 10nF)')
@click.option('-o', '--output', default='bode_output', type=str,
              help='Output filename (without extension)')
@click.option('--r-tolerance', default='1%', type=str,
              help='Resistor tolerance: 5%% (E24) or 1%% (E96)')
@click.option('--c-tolerance', default='1%', type=str,
              help='Capacitor tolerance: 5%% (E24) or 1%% (E96)')
def design(frequency, order, filter_type, ripple, capacitor, output,
           r_tolerance, c_tolerance):
    """Design a filter and generate Bode plot + SPICE netlist."""

    print("\n" + "=" * 60)
    print("  FILTER SYNTHESIZER")
    print("=" * 60)

    # validate order is even
    if order % 2 != 0:
        print(f"\n  WARNING: Order {order} is odd. Using order {order + 1} (next even).")
        order = order + 1

    # create spec
    ft = FilterType(filter_type)
    spec = FilterSpec(
        type=ft,
        fc=frequency,
        order=order,
        ripple_db=ripple,
    )

    print(f"\n  Designing {filter_type} filter:")
    print(f"    Cutoff frequency: {frequency:.3g} Hz")
    print(f"    Order: {order}")
    print(f"    Capacitor value: {capacitor*1e9:.1f} nF")

    # calculate ideal design
    print("\n  Calculating ideal component values...")
    ideal_design = calculate_filter(spec, c_fixed=capacitor)

    # print ideal values
    for i, (r, c, k) in enumerate(zip(
        ideal_design.stage_rs,
        ideal_design.stage_cs,
        ideal_design.stage_gains,
    )):
        fc_stage = 1 / (2 * 3.14159 * r * c)
        print(f"    Stage {i+1}: R={r/1e3:.3f}k ohm, C={c*1e9:.1f} nF, K={k:.3f} (fc={fc_stage:.1f} Hz)")

    # snap to commercial values
    print("\n  Snapping to commercial component values...")
    snapped = snap_design(ideal_design, c_tolerance, r_tolerance)

    # print deviation report
    print_deviation_report(snapped)

    # generate Bode plot
    print("\n  Generating Bode plot...")
    plot_bode_comparison(ideal_design, ideal_design, frequency,
                         title=f"{filter_type.title()} Filter - fc={frequency:.0f}Hz, Order={order}",
                         save_path=f"{output}.png")

    # generate SPICE netlist
    print("\n  Generating SPICE netlist...")
    save_spice_netlist(ideal_design, f"{output}.cir")

    print("\n  Done!")
    print("=" * 60)


@cli.command()
@click.option('-f', '--frequency', required=True, type=float,
              help='Cutoff frequency in Hz')
@click.option('-n', '--order', required=True, type=int,
              help='Filter order (must be even)')
@click.option('-t', '--type', 'filter_type', default='butterworth',
              type=click.Choice(['butterworth', 'chebyshev1', 'chebyshev2'],
                                case_sensitive=False),
              help='Filter type')
@click.option('-r', '--ripple', default=0.5, type=float,
              help='Ripple in dB for Chebyshev')
def analyze(frequency, order, filter_type, ripple):
    """Analyze a filter design without generating files."""

    if order % 2 != 0:
        order = order + 1

    ft = FilterType(filter_type)
    spec = FilterSpec(type=ft, fc=frequency, order=order, ripple_db=ripple)

    print(f"\n  Analyzing {filter_type} filter: fc={frequency}Hz, order={order}")

    design = calculate_filter(spec)

    print(f"\n  Poles (normalized):")
    for i, bq in enumerate(design.biquads):
        print(f"    Stage {i+1}: Q={bq.q:.4f}, w0={bq.w0:.4f} rad/s")

    print(f"\n  Component values:")
    for i, (r, c, k) in enumerate(zip(design.stage_rs, design.stage_cs, design.stage_gains)):
        fc_calc = 1 / (2 * 3.14159 * r * c)
        print(f"    Stage {i+1}: R={r/1e3:.3f}k, C={c*1e9:.1f}nF, K={k:.3f}")
        print(f"      Rf={(k-1)*10e3/1e3:.2f}k, Rg=10k")
        print(f"      fc={fc_calc:.1f}Hz")


# ============================================================
# Main
# ============================================================

if __name__ == '__main__':
    cli()
