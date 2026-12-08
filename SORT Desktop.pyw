# -*- coding: utf-8 -*-
"""Double-click launcher for SORT Desktop.

Uses the private environment in .venv-desktop when it exists (created by
"SORT Desktop.bat" on first run), so the app never starts under a Python that
lacks its packages. Without that environment it tries the current Python and,
if packages are missing, runs the setup in "SORT Desktop.bat".
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if os.name == "nt":
    VENV_PY = os.path.join(HERE, ".venv-desktop", "Scripts", "pythonw.exe")
else:
    VENV_PY = os.path.join(HERE, ".venv-desktop", "bin", "python")


def _in_venv():
    return os.path.abspath(sys.prefix).lower() == os.path.join(HERE, ".venv-desktop").lower()


if os.path.exists(VENV_PY) and not _in_venv():
    subprocess.Popen([VENV_PY, "-m", "sort_desktop"] + sys.argv[1:], cwd=HERE)
    sys.exit(0)

sys.path.insert(0, HERE)
try:
    import geopandas  # noqa: F401
    import PySide6  # noqa: F401
    import rasterio  # noqa: F401
except ImportError:
    bat = os.path.join(HERE, "SORT Desktop.bat")
    if os.name == "nt" and os.path.exists(bat):
        subprocess.Popen(["cmd", "/c", bat] + sys.argv[1:], cwd=HERE,
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        sys.exit(0)
    sys.stderr.write("SORT Desktop needs the packages in requirements-desktop.txt.\n"
                     "Run ./run_desktop.sh (or pip install -r requirements-desktop.txt).\n")
    sys.exit(1)

from sort_desktop.app import main  # noqa: E402

sys.exit(main())
