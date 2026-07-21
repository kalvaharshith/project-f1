"""
F1 Pulse — Arcade Telemetry Viewer Demo Launcher
Run this to open the interactive F1 telemetry visualization.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from demos.arcade_telemetry_viewer import main

if __name__ == "__main__":
    main()
