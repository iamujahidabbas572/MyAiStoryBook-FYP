"""
Utility functions for cleaning raw LLM (Ollama) output.

`ollama run` is an interactive CLI tool.  When its stdout is captured via
subprocess, ANSI terminal escape sequences (cursor movement, line clears,
etc.) leak into the output.  This module provides a single function to
strip them, which every agent should call immediately after decoding the
subprocess stdout.
"""

import re

# Matches all common ANSI escape sequences:
#   CSI sequences:  ESC [ <params> <final byte>        e.g.  \x1b[2D, \x1b[K
#   OSC sequences:  ESC ] ... ST                       (window title, etc.)
#   Simple escapes: ESC <single char>                  e.g.  \x1b(B
_ANSI_RE = re.compile(
    r'\x1b'          # ESC character
    r'(?:'
    r'\[[0-9;]*[A-Za-z]'   # CSI sequences  (e.g. \x1b[2D, \x1b[K, \x1b[0m)
    r'|\][^\x07]*\x07'     # OSC sequences  (terminated by BEL)
    r'|\][^\x1b]*\x1b\\\\'  # OSC sequences  (terminated by ST = ESC \)
    r'|[^[\]]'             # Two-char escapes (e.g. \x1b(B)
    r')'
)


def strip_ansi(text: str) -> str:
    """Remove all ANSI terminal escape sequences from *text*."""
    return _ANSI_RE.sub('', text)
