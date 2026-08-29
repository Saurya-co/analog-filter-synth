"""
run.py - PyInstaller entry point

This file exists because PyInstaller has issues with relative imports
when building a single-file exe. Instead of 'from .gui import ...' we
use absolute imports here. It's a bit ugly but it works.

The path manipulation below ensures the package can find its modules
when running as a frozen exe (bundled by PyInstaller) vs running as
a normal Python script.

TODO: figure out if there's a cleaner way to do this. I've seen people
use __main__.py with hooks but this approach was simpler to get working.
"""

import sys
import os

# When PyInstaller bundles the exe, it extracts files to a temp folder
# (sys._MEIPASS). But our package modules are in the 'filter_synthesizer'
# folder. This path hack ensures Python can find them.
#
# When running as a normal script (not frozen), we just add the current
# directory to the path which is the standard approach.
if getattr(sys, 'frozen', False):
    # running as exe - PyInstaller sets sys._MEIPASS to the temp extract dir
    base_path = sys._MEIPASS
else:
    # running as normal Python script
    base_path = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, base_path)

# import and launch the GUI directly
# we use absolute import here (not relative) to avoid PyInstaller issues
from filter_synthesizer.gui import launch_gui

if __name__ == '__main__':
    launch_gui()
