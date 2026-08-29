"""
gui.py - Tkinter GUI for the Filter Synthesizer

I built this GUI so people don't have to touch the command line.
It shows all the filter inputs, component values, Bode plot,
and SPICE netlist in one window. Not the prettiest UI ever but
it works and does the job.

Note: tkinter is included with Python on Windows. On Linux you
might need to install python3-tk separately (sudo apt install python3-tk).

Launch with:
    python -m filter_synthesizer gui
    # or
    filter-synthesizer gui
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

# matplotlib backend must be set before importing pyplot or Figure
# 'TkAgg' works well with tkinter. Had some issues with 'Agg' which
# doesn't render to screen. This took me a while to figure out.
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from .filter_design import (
    FilterType, FilterSpec, calculate_filter
)
from .snapping import snap_design
from .bode import generate_bode_data
from .spice import generate_spice_netlist


# Standard capacitor values (nF) that are easy to source from
# places like Mouser, Digikey, LCSC. I picked these because they
# cover most filter design ranges without being overwhelming.
# TODO: maybe add 0.1nF and 1uF later if users need them
STANDARD_CAPS_NF = [
    "1", "1.5", "2.2", "3.3", "4.7", "6.8",
    "10", "15", "22", "33", "47", "68",
    "100", "150", "220", "330", "470", "680",
]


# ============================================================
# Tooltip helper class
# ============================================================

class ToolTip:
    """
    Simple tooltip that shows text when you hover over a widget.
    
    Found this pattern on StackOverflow. It's not perfect - the
    tooltip sometimes appears in weird positions if you move the
    mouse quickly, but it's good enough for our purposes.
    
    To use: ToolTip(some_widget, "text to show")
    """

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip_window = None
        # bind mouse events
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, event=None):
        if self.tip_window:
            return
        # position tooltip near the widget
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + 25
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)  # no title bar
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(
            tw, text=self.text, justify=tk.LEFT,
            background="#ffffe0", relief=tk.SOLID, borderwidth=1,
            font=("Segoe UI", 9)  # Segoe UI looks nice on Windows
        )
        label.pack()

    def _hide(self, event=None):
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


# ============================================================
# Main GUI class
# ============================================================

class FilterGUI:
    """
    Main GUI window for the Filter Synthesizer.
    
    The layout is basically:
    - Top: input fields for filter specs
    - Middle left: component values text
    - Middle right: Bode plot (matplotlib embedded)
    - Bottom: SPICE netlist text
    - Status bar: messages + export buttons
    
    I used grid layout for the main frames so resizing works
    properly. Inside each frame I used pack() because it's
    simpler for horizontal rows of widgets.
    
    Known issues:
    - The Bode plot doesn't resize perfectly when window is very small
    - Tooltip position can be weird if widget is near screen edge
    - No undo/redo for input fields (would be nice but not critical)
    """

    def __init__(self, root):
        self.root = root
        self.root.title("Analog Filter Synthesizer")
        self.root.geometry("950x800")
        self.root.minsize(850, 700)

        # configure grid weights for proper resizing
        # row 2 (mid frame) and row 3 (spice frame) should expand
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)
        self.root.rowconfigure(3, weight=1)

        # store current design state so we can export later
        self.current_design = None
        self.current_report = None

        self._create_widgets()
        self._bind_keyboard()

    # ================================================
    # Widget creation
    # ================================================

    def _create_widgets(self):
        """Build all the GUI widgets."""
        self._create_input_frame()
        self._create_mid_frame()
        self._create_spice_frame()
        self._create_status_bar()

    def _create_input_frame(self):
        """Create the top input frame with all filter spec fields."""
        input_frame = ttk.LabelFrame(
            self.root, text=" Filter Specifications ", padding=12
        )
        input_frame.grid(row=0, column=0, padx=10, pady=(10, 5), sticky=tk.EW)

        # --- Row 0: main inputs in a horizontal line ---
        row0 = ttk.Frame(input_frame)
        row0.pack(fill=tk.X)

        # filter type dropdown
        ttk.Label(row0, text="Filter Type:").pack(side=tk.LEFT, padx=(0, 4))
        self.type_var = tk.StringVar(value="butterworth")
        type_combo = ttk.Combobox(
            row0, textvariable=self.type_var, width=14,
            values=["butterworth", "chebyshev1", "chebyshev2"],
            state="readonly"
        )
        type_combo.pack(side=tk.LEFT, padx=(0, 15))

        # cutoff frequency entry
        ttk.Label(row0, text="Fc (Hz):").pack(side=tk.LEFT, padx=(0, 4))
        self.fc_var = tk.StringVar(value="1000")
        fc_entry = ttk.Entry(row0, textvariable=self.fc_var, width=10)
        fc_entry.pack(side=tk.LEFT, padx=(0, 15))

        # filter order dropdown (only even values)
        ttk.Label(row0, text="Order:").pack(side=tk.LEFT, padx=(0, 4))
        self.order_var = tk.StringVar(value="2")
        order_combo = ttk.Combobox(
            row0, textvariable=self.order_var, width=4,
            values=["2", "4", "6", "8"],
            state="readonly"
        )
        order_combo.pack(side=tk.LEFT, padx=(0, 15))

        # capacitor value - dropdown with editable field
        # user can either select a standard value OR type a custom value
        ttk.Label(row0, text="Capacitor:").pack(side=tk.LEFT, padx=(0, 4))
        self.cap_var = tk.StringVar(value="10")
        cap_combo = ttk.Combobox(
            row0, textvariable=self.cap_var, width=8,
            values=STANDARD_CAPS_NF
        )
        cap_combo.pack(side=tk.LEFT, padx=(0, 2))
        ttk.Label(row0, text="nF").pack(side=tk.LEFT, padx=(0, 15))

        # ripple entry (only used for Chebyshev filters)
        ttk.Label(row0, text="Ripple (dB):").pack(side=tk.LEFT, padx=(0, 4))
        self.ripple_var = tk.StringVar(value="0.5")
        ripple_entry = ttk.Entry(row0, textvariable=self.ripple_var, width=6)
        ripple_entry.pack(side=tk.LEFT, padx=(0, 15))

        # --- Row 1: design button ---
        row1 = ttk.Frame(input_frame)
        row1.pack(fill=tk.X, pady=(8, 0))

        self.design_btn = ttk.Button(
            row1, text="Design Filter", command=self._on_design
        )
        self.design_btn.pack(side=tk.LEFT)

        # add tooltips to all the input widgets
        # this helps users understand what each field does
        ToolTip(type_combo,
                "Butterworth: maximally flat passband\n"
                "Chebyshev1: equiripple passband, sharper rolloff\n"
                "Chebyshev2: equiripple stopband, flat passband")
        ToolTip(fc_entry,
                "Cutoff frequency in Hz\n"
                "This is the -3dB point of the filter")
        ToolTip(order_combo,
                "Filter order (must be even)\n"
                "Higher order = steeper rolloff\n"
                "2nd order = -40dB/dec, 4th = -80dB/dec")
        ToolTip(cap_combo,
                "Capacitor value in nF\n"
                "Select standard value or type custom\n"
                "Examples: 1, 10, 47, 100, 2.2, 4.7")
        ToolTip(ripple_entry,
                "Passband ripple in dB\n"
                "Only used for Chebyshev filters\n"
                "Typical: 0.1 to 3.0 dB")
        ToolTip(self.design_btn,
                "Calculate filter components and\n"
                "display Bode plot + SPICE netlist")

    def _create_mid_frame(self):
        """Create the middle frame with component values and Bode plot."""
        mid_frame = ttk.Frame(self.root)
        mid_frame.grid(row=2, column=0, padx=10, pady=5, sticky=tk.NSEW)
        mid_frame.columnconfigure(1, weight=1)  # plot expands
        mid_frame.rowconfigure(0, weight=1)

        # --- Left: component values ---
        comp_frame = ttk.LabelFrame(
            mid_frame, text=" Component Values ", padding=8
        )
        comp_frame.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 5))

        self.comp_text = scrolledtext.ScrolledText(
            comp_frame, width=38, height=16, font=("Consolas", 10),
            state=tk.DISABLED, bg="#f8f8f8"  # light gray background
        )
        self.comp_text.pack(fill=tk.BOTH, expand=True)

        # --- Right: Bode plot ---
        plot_frame = ttk.LabelFrame(
            mid_frame, text=" Bode Plot ", padding=5
        )
        plot_frame.grid(row=0, column=1, sticky=tk.NSEW, padx=(5, 0))

        # matplotlib figure for the Bode plot
        # using subplots_adjust instead of tight_layout because
        # tight_layout caused some issues with TkAgg backend
        self.fig = Figure(figsize=(5.5, 4.5), dpi=100, facecolor="white")
        self.ax_mag = self.fig.add_subplot(211)
        self.ax_phase = self.fig.add_subplot(212)
        self.fig.subplots_adjust(
            hspace=0.35, left=0.12, right=0.95, top=0.95, bottom=0.1
        )

        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _create_spice_frame(self):
        """Create the bottom SPICE netlist display frame."""
        spice_frame = ttk.LabelFrame(
            self.root, text=" SPICE Netlist (for LTspice / Ngspice) ", padding=5
        )
        spice_frame.grid(row=3, column=0, padx=10, pady=(5, 5), sticky=tk.NSEW)

        self.spice_text = scrolledtext.ScrolledText(
            spice_frame, height=10, font=("Consolas", 9),
            state=tk.DISABLED, bg="#f8f8f8"
        )
        self.spice_text.pack(fill=tk.BOTH, expand=True)

    def _create_status_bar(self):
        """Create the bottom status bar with messages and export buttons."""
        status_frame = ttk.Frame(self.root)
        status_frame.grid(row=4, column=0, padx=10, pady=(0, 10), sticky=tk.EW)

        # status message on the left
        self.status_var = tk.StringVar(
            value="Ready  -  Enter filter specs and click Design Filter"
        )
        status_label = ttk.Label(
            status_frame, textvariable=self.status_var,
            foreground="#555555"
        )
        status_label.pack(side=tk.LEFT)

        # export buttons on the right
        # buttons start disabled, enabled after first design
        btn_frame = ttk.Frame(status_frame)
        btn_frame.pack(side=tk.RIGHT)

        self.btn_save_spice = ttk.Button(
            btn_frame, text="Export SPICE Netlist (.cir)",
            command=self._save_spice
        )
        self.btn_save_spice.pack(side=tk.RIGHT, padx=(5, 0))

        self.btn_save_bode = ttk.Button(
            btn_frame, text="Export Bode Plot (.png)",
            command=self._save_bode
        )
        self.btn_save_bode.pack(side=tk.RIGHT, padx=(5, 0))

        ToolTip(self.btn_save_bode,
                "Save Bode plot as PNG image\n"
                "Can be opened in any image viewer")
        ToolTip(self.btn_save_spice,
                "Save SPICE netlist as .cir file\n"
                "Open in LTspice or Ngspice to simulate")

        # start with export buttons disabled
        # (nothing to export until user designs a filter)
        self.btn_save_bode.config(state=tk.DISABLED)
        self.btn_save_spice.config(state=tk.DISABLED)

    # ================================================
    # Keyboard shortcuts
    # ================================================

    def _bind_keyboard(self):
        """
        Bind keyboard shortcuts.
        
        Enter = design filter (same as clicking the button)
        Ctrl+S = export SPICE netlist
        Ctrl+Shift+S = export Bode plot
        
        Note: on macOS it would be Cmd instead of Ctrl, but
        this project is mainly for Windows/Linux.
        """
        self.root.bind("<Return>", lambda e: self._on_design())
        self.root.bind("<Control-s>", lambda e: self._save_spice())
        self.root.bind("<Control-S>", lambda e: self._save_bode())

    # ================================================
    # Design logic
    # ================================================

    def _on_design(self):
        """
        Handle the Design button click.
        
        This is the main function that ties everything together:
        1. Parse inputs from the GUI
        2. Validate them
        3. Calculate filter design
        4. Snap to commercial values
        5. Update all displays
        """
        try:
            # get values from input fields
            filter_type = self.type_var.get()
            fc = float(self.fc_var.get())
            order = int(self.order_var.get())
            cap_nf = float(self.cap_var.get())
            ripple = float(self.ripple_var.get())

            # basic validation
            if fc <= 0:
                raise ValueError("Cutoff frequency must be positive")
            if cap_nf <= 0:
                raise ValueError("Capacitor value must be positive")
            if ripple < 0:
                raise ValueError("Ripple cannot be negative")

            # ensure even order (odd orders need 1st-order section
            # which we don't support yet - TODO for future)
            if order % 2 != 0:
                order += 1
                self.order_var.set(str(order))

            # convert nF to Farads
            cap_f = cap_nf * 1e-9

            # create filter spec and calculate
            ft = FilterType(filter_type)
            spec = FilterSpec(
                type=ft, fc=fc, order=order, ripple_db=ripple
            )

            # show loading state while calculating
            # (calculation is fast but good practice for UX)
            self.status_var.set("Designing filter...")
            self.design_btn.config(state=tk.DISABLED)
            self.root.update()

            # THE MAIN CALCULATION
            design = calculate_filter(spec, c_fixed=cap_f)
            report = snap_design(design)

            # store for later (export functions need these)
            self.current_design = design
            self.current_report = report

            # update all the display panels
            self._update_components(design, report)
            self._update_bode_plot(design)
            self._update_spice(design)

            # enable export buttons now that we have data
            self.btn_save_bode.config(state=tk.NORMAL)
            self.btn_save_spice.config(state=tk.NORMAL)

            # show success message with useful info
            self.status_var.set(
                f"Designed {filter_type} filter @ {fc:.0f} Hz, order {order}  |  "
                f"fc error: {report.fc_deviation:+.2f}%  |  "
                f"Press Enter to redesign, Ctrl+S to export"
            )

        except ValueError as e:
            messagebox.showerror("Input Error", str(e))
            self.status_var.set(f"Error: {e}")
        except Exception as e:
            # catch-all for unexpected errors
            # in a real app I'd log this to a file
            messagebox.showerror("Error", str(e))
            self.status_var.set(f"Error: {e}")
        finally:
            # always re-enable the design button
            self.design_btn.config(state=tk.NORMAL)

    # ================================================
    # Display update functions
    # ================================================

    def _update_components(self, design, report):
        """
        Update the component values text display.
        
        Shows ideal vs snapped values for each stage,
        plus the overall performance deviation.
        """
        self.comp_text.config(state=tk.NORMAL)
        self.comp_text.delete(1.0, tk.END)

        lines = []
        lines.append(f"  Filter: {design.spec.type.value.title()}")
        lines.append(f"  Order:  {design.spec.order}")
        lines.append(f"  Fc:     {design.overall_fc:.0f} Hz")
        lines.append(f"  Stages: {design.stage_count}")
        lines.append("")
        lines.append("  " + "-" * 34)

        for stage in report.stages:
            lines.append(f"  Stage {stage.stage_num}:")
            lines.append(f"    R:  {stage.ideal_r/1e3:.3f} -> {stage.snapped_r/1e3:.3f} kohm")
            lines.append(f"    C:  {stage.ideal_c*1e9:.1f} nF")
            lines.append(f"    K:  {stage.ideal_k:.4f}")
            lines.append(f"    Rf: {stage.gain_r_feedback/1e3:.2f} kohm")
            lines.append(f"    Rg: {stage.gain_r_ground/1e3:.2f} kohm")
            lines.append("")

        lines.append("  " + "-" * 34)
        lines.append(f"  Ideal fc: {report.ideal_fc:.2f} Hz")
        lines.append(f"  Real fc:  {report.real_fc:.2f} Hz  ({report.fc_deviation:+.2f}%)")
        lines.append(f"  Ideal Q:  {report.ideal_q:.4f}")
        lines.append(f"  Real Q:   {report.real_q:.4f}  ({report.q_deviation:+.2f}%)")

        self.comp_text.insert(tk.END, "\n".join(lines))
        self.comp_text.config(state=tk.DISABLED)

    def _update_bode_plot(self, design):
        """
        Update the embedded Bode plot.
        
        Draws magnitude and phase response on the matplotlib figure.
        The -3dB line and fc marker help visualize the filter performance.
        """
        self.ax_mag.clear()
        self.ax_phase.clear()

        try:
            freqs, mag_db, phase_deg = generate_bode_data(design)

            # --- Magnitude plot ---
            self.ax_mag.semilogx(freqs, mag_db, 'b-', linewidth=1.5, label='Response')
            self.ax_mag.axhline(y=-3, color='r', linestyle='--', alpha=0.6,
                              linewidth=1, label='-3dB')
            self.ax_mag.axvline(x=design.overall_fc, color='green', linestyle='--',
                              alpha=0.6, linewidth=1, label='fc')
            self.ax_mag.set_ylabel('Magnitude (dB)', fontsize=9)
            self.ax_mag.set_title(
                f'{design.spec.type.value.title()} Filter  |  '
                f'fc={design.overall_fc:.0f}Hz  |  Order={design.spec.order}',
                fontsize=10, fontweight='bold'
            )
            self.ax_mag.grid(True, which='both', alpha=0.25)
            self.ax_mag.legend(fontsize=7, loc='lower left')

            # set y-axis limits with some padding
            y_min = min(mag_db.min(), -20) - 5
            y_max = max(mag_db.max(), 5) + 5
            self.ax_mag.set_ylim([y_min, y_max])

            # --- Phase plot ---
            self.ax_phase.semilogx(freqs, phase_deg, 'b-', linewidth=1.5)
            self.ax_phase.axvline(x=design.overall_fc, color='green', linestyle='--',
                                alpha=0.6, linewidth=1)
            self.ax_phase.set_xlabel('Frequency (Hz)', fontsize=9)
            self.ax_phase.set_ylabel('Phase (deg)', fontsize=9)
            self.ax_phase.grid(True, which='both', alpha=0.25)

            self.canvas.draw()

        except Exception as e:
            # if plotting fails, show error message on the plot
            # rather than crashing the whole app
            self.ax_mag.text(0.5, 0.5, f"Plot error:\n{e}",
                           transform=self.ax_mag.transAxes, ha='center', fontsize=10)
            self.canvas.draw()

    def _update_spice(self, design):
        """Update the SPICE netlist text display."""
        netlist = generate_spice_netlist(design)

        self.spice_text.config(state=tk.NORMAL)
        self.spice_text.delete(1.0, tk.END)
        self.spice_text.insert(tk.END, netlist)
        self.spice_text.config(state=tk.DISABLED)

    # ================================================
    # Export functions
    # ================================================

    def _save_bode(self):
        """Save the Bode plot to a PNG file."""
        if self.current_design is None:
            messagebox.showinfo("Info", "Design a filter first, then export.")
            return

        # file dialog for save location
        from tkinter import filedialog
        filepath = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG image", "*.png"), ("All files", "*.*")],
            initialfile="bode_output.png",
            title="Export Bode Plot as PNG"
        )
        if filepath:
            self.fig.savefig(filepath, dpi=150, bbox_inches='tight',
                           facecolor='white')
            self.status_var.set(f"Bode plot exported: {filepath}")

    def _save_spice(self):
        """Save the SPICE netlist to a .cir file."""
        if self.current_design is None:
            messagebox.showinfo("Info", "Design a filter first, then export.")
            return

        from tkinter import filedialog
        filepath = filedialog.asksaveasfilename(
            defaultextension=".cir",
            filetypes=[("SPICE netlist", "*.cir"), ("All files", "*.*")],
            initialfile="filter_output.cir",
            title="Export SPICE Netlist"
        )
        if filepath:
            netlist = generate_spice_netlist(self.current_design)
            with open(filepath, 'w') as f:
                f.write(netlist)
            self.status_var.set(f"SPICE netlist exported: {filepath}")


# ============================================================
# Entry point
# ============================================================

def launch_gui():
    """
    Launch the GUI application.
    
    Called from cli.py when user runs: filter-synthesizer gui
    Or can be run directly: python -m filter_synthesizer.gui
    """
    root = tk.Tk()
    app = FilterGUI(root)
    root.mainloop()


if __name__ == '__main__':
    launch_gui()
