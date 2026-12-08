# -*- coding: utf-8 -*-
"""Start one headless QGIS for the integration tests."""

import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
for p in ("/usr/share/qgis/python/plugins", "/usr/lib/qgis/python/plugins"):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.append(p)

from qgis.core import QgsApplication  # noqa: E402

_APP = None


@pytest.fixture(scope="session", autouse=True)
def qgis_app():
    global _APP
    if _APP is None:
        _APP = QgsApplication([], True)
        _APP.initQgis()
        try:
            from processing.core.Processing import Processing
            Processing.initialize()
        except Exception as e:  # noqa: BLE001
            print("Processing not available:", e)
    yield _APP
