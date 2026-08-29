"""
cli.py - Command-line interface

This is the main entry point for the filter synthesizer tool.
Uses Click for argument parsing because it's cleaner than argparse
and the decorators make the code more readable.

Usage:
    python -m filter_synthesizer design -f 1000 -n 2 -t butterworth
    python -m filter_synthesizer design -f 10000 -n 4 -t chebyshev1 -r 1.0

Or if installed as a package:
    filter-synthesizer design -f 1000 -n 2

I chose Click over argparse because:
1. Decorators are cleaner than argparse's class-based approach
2. Built-in help generation
3. Type checking and validation out of the box
4. Easy to add subcommands (design, analyze, gui)
"""

import click
import sys
import os

# add parent directory to path so we can import the package
# when running directly (not installed via pip)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from filter_synthesizer.filter_design import (
    FilterType, FilterSpec, calculate_filter
)
from filter_synthesizer.snapping import snap_design, print_deviation_report
from filter_synthesizer.bode import plot_bode_comparison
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
    """
    Design a filter and generate Bode plot + SPICE netlist.

    Example:
        filter-synthesizer design -f 1000 -n 2 -t butterworth
        filter-synthesizer design -f 10000 -n 4 -t chebyshev1 -r 1.0
    """

    print("\n" + "=" * 60)
    print("  FILTER SYNTHESIZER")
    print("=" * 60)

    # validate order is even - we don't support odd orders yet
    # because they need a 1st-order RC section which we haven't implemented
    if order % 2 != 0:
        print(f"\n  WARNING: Order {order} is odd. Using order {order + 1} (next even).")
        order = order + 1

    # create filter specification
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

    # calculate ideal component values from filter math
    print("\n  Calculating ideal component values...")
    ideal_design = calculate_filter(spec, c_fixed=capacitor)

    # print ideal values for each stage
    for i, (r, c, k) in enumerate(zip(
        ideal_design.stage_rs,
        ideal_design.stage_cs,
        ideal_design.stage_gains,
    )):
        fc_stage = 1 / (2 * 3.14159 * r * c)
        print(f"    Stage {i+1}: R={r/1e3:.3f}k ohm, C={c*1e9:.1f} nF, K={k:.3f} (fc={fc_stage:.1f} Hz)")

    # snap ideal values to commercial E24/E96 components
    # this is where the real-world vs textbook comparison happens
    print("\n  Snapping to commercial component values...")
    snapped = snap_design(ideal_design, c_tolerance, r_tolerance)

    # show how much the real values deviate from ideal
    print_deviation_report(snapped)

    # generate Bode plot comparing ideal vs real response
    print("\n  Generating Bode plot...")
    plot_bode_comparison(ideal_design, ideal_design, frequency,
                         title=f"{filter_type.title()} Filter - fc={frequency:.0f}Hz, Order={order}",
                         save_path=f"{output}.png")

    # generate SPICE netlist for simulation in LTspice/Ngspice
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
    """
    Analyze a filter design without generating files.

    Useful for checking the math without creating output files.
    Shows poles and component values for each stage.
    """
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


@cli.command()
def gui():
    """
    Launch the GUI application.

    Opens a desktop window with input fields, Bode plot,
    component values, and SPICE netlist viewer.
    """
    try:
        from .gui import launch_gui
        launch_gui()
    except ImportError as e:
        print(f"  Error: Could not launch GUI. {e}")
        print("  Make sure tkinter is installed (usually comes with Python).")
    except Exception as e:
        print(f"  Error launching GUI: {e}")


# ============================================================
# Main
# ============================================================

if __name__ == '__main__':
    cli()
