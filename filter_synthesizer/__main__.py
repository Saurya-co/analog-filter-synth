"""
__main__.py - Entry point for 'python -m filter_synthesizer'

This is what runs when you type:
    python -m filter_synthesizer design -f 1000 -n 2
    python -m filter_synthesizer gui

It just imports the CLI group and runs it. The CLI handles
all the argument parsing and routing to the right command
(design, analyze, or gui).
"""

from .cli import cli

if __name__ == '__main__':
    cli()
