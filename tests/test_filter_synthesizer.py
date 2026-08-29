"""
test_filter_synthesizer.py - Unit tests

Run with: python -m pytest tests/ -v
Or: python -m unittest tests.test_filter_synthesizer

These tests verify the core math and snapping logic works correctly.
Nothing too fancy - just making sure the numbers add up.
"""

import math
import unittest

from filter_synthesizer.components import (
    E24, E96, snap_value, snap_resistor, snap_capacitor, format_value
)
from filter_synthesizer.filter_design import (
    FilterType, FilterSpec, BiquadStage, FilterDesign,
    calculate_filter, butterworth_poles, poles_to_biquads,
    design_sallen_key_stage,
)
from filter_synthesizer.snapping import snap_design, analyze_sallen_key


class TestComponents(unittest.TestCase):
    """Test component series and snapping."""

    def test_e24_has_24_values(self):
        self.assertEqual(len(E24), 24)

    def test_e96_has_96_values(self):
        self.assertEqual(len(E96), 96)

    def test_snap_value_finds_nearest(self):
        # 12345 ohm should snap close to 12.4k in E96
        result = snap_value(12345, E96, [1e3, 10e3, 100e3])
        self.assertAlmostEqual(result, 12400, delta=200)

    def test_snap_resistor(self):
        # snap 12345 ohm -> nearest E96 value
        result = snap_resistor(12345, "1%")
        # should be around 12.4k
        self.assertAlmostEqual(result, 12400, delta=200)

    def test_snap_capacitor(self):
        # snap 12.3nF -> nearest E96 value
        result = snap_capacitor(12.3e-9, "1%")
        # should be around 12.4nF
        self.assertAlmostEqual(result, 12.4e-9, delta=0.1e-9)

    def test_format_value_kilo(self):
        result = format_value(15000, "ohm")
        self.assertIn("k", result)

    def test_format_value_nano(self):
        result = format_value(10e-9, "F")
        self.assertIn("n", result)


class TestButterworthPoles(unittest.TestCase):
    """Test Butterworth pole calculation."""

    def test_2nd_order_poles(self):
        poles = butterworth_poles(2)
        self.assertEqual(len(poles), 2)
        # for 2nd order Butterworth, poles at -0.707 +/- j0.707
        # (normalized to w0=1)
        for pole in poles:
            self.assertAlmostEqual(abs(pole), 1.0, places=5)

    def test_4th_order_poles(self):
        poles = butterworth_poles(4)
        self.assertEqual(len(poles), 4)
        # all poles should be in left half plane
        for pole in poles:
            self.assertLess(pole.real, 0)


class TestPolesToBiquads(unittest.TestCase):
    """Test grouping poles into biquad sections."""

    def test_2_poles_make_1_biquad(self):
        poles = butterworth_poles(2)
        biquads = poles_to_biquads(poles)
        self.assertEqual(len(biquads), 1)

    def test_4_poles_make_2_biquads(self):
        poles = butterworth_poles(4)
        biquads = poles_to_biquads(poles)
        self.assertEqual(len(biquads), 2)


class TestSallenKeyDesign(unittest.TestCase):
    """Test Sallen-Key stage design."""

    def test_design_stage(self):
        stage = BiquadStage(w0=2*math.pi*1000, q=0.707)
        r, c, k = design_sallen_key_stage(stage, c_fixed=10e-9)

        # R should be around 15.9k for fc=1kHz, C=10nF
        self.assertAlmostEqual(r, 1/(2*math.pi*1000*10e-9), delta=100)

        # K should be 3 - 1/0.707 = 1.586
        self.assertAlmostEqual(k, 3 - 1/0.707, delta=0.01)

    def test_gain_equation(self):
        # for Butterworth Q=0.707, K should be 1.586
        stage = BiquadStage(w0=1, q=1/math.sqrt(2))
        _, _, k = design_sallen_key_stage(stage)
        self.assertAlmostEqual(k, 3 - math.sqrt(2), delta=0.01)


class TestAnalyzeSallenKey(unittest.TestCase):
    """Test analysis of a Sallen-Key stage from component values."""

    def test_ideal_values(self):
        # R=15.915k, C=10nF, K=1.586 -> fc=1000Hz, Q=0.707
        r = 1 / (2 * math.pi * 1000 * 10e-9)
        c = 10e-9
        k = 3 - 1/0.707

        fc, q = analyze_sallen_key(r, r, c, c, k)
        self.assertAlmostEqual(fc, 1000, delta=1)
        self.assertAlmostEqual(q, 0.707, delta=0.01)

    def test_realistic_values(self):
        # use snapped values and check we're close
        r = 15.8e3
        c = 10e-9
        k = 1.586

        fc, q = analyze_sallen_key(r, r, c, c, k)
        # should be close to 1007Hz
        self.assertAlmostEqual(fc, 1007, delta=10)
        self.assertAlmostEqual(q, 0.707, delta=0.01)


class TestCalculateFilter(unittest.TestCase):
    """Test full filter calculation pipeline."""

    def test_butterworth_2nd_order(self):
        spec = FilterSpec(
            type=FilterType.BUTTERWORTH,
            fc=1000,
            order=2,
        )
        design = calculate_filter(spec)

        self.assertEqual(len(design.biquads), 1)
        self.assertEqual(design.stage_count, 1)
        self.assertAlmostEqual(design.overall_fc, 1000)

    def test_butterworth_4th_order(self):
        spec = FilterSpec(
            type=FilterType.BUTTERWORTH,
            fc=1000,
            order=4,
        )
        design = calculate_filter(spec)

        self.assertEqual(len(design.biquads), 2)
        self.assertEqual(design.stage_count, 2)


class TestSnapping(unittest.TestCase):
    """Test commercial value snapping."""

    def test_snap_design_returns_report(self):
        spec = FilterSpec(
            type=FilterType.BUTTERWORTH,
            fc=1000,
            order=2,
        )
        design = calculate_filter(spec)
        report = snap_design(design)

        self.assertEqual(len(report.stages), 1)
        self.assertGreater(report.ideal_fc, 0)
        self.assertGreater(report.real_fc, 0)


if __name__ == '__main__':
    unittest.main()
