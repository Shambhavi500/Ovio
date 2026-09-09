#!/usr/bin/env python
"""
OVIO DaVinci Worker Launcher.
Run this from a shell that has DaVinci Resolve's Python environment in sys.path.

Usage:
    py worker_server.py

Or, from DaVinci Resolve's Script menu, navigate to this file.
"""
import os
import sys

# Add DaVinci scripting modules to path
RESOLVE_PATHS = [
    r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules",
    "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules",
]

for p in RESOLVE_PATHS:
    if os.path.exists(p) and p not in sys.path:
        sys.path.append(p)
        print(f"[Worker] Added Resolve module path: {p}")

from resolve_worker import run_worker  # noqa: E402
run_worker()
