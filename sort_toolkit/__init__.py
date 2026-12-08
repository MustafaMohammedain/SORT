# -*- coding: utf-8 -*-
"""SORT – Spatial Ordering & Ranking Toolkit for QGIS.

Copyright (C) 2026 Mustafa Mohammedain
Licensed under the GNU General Public License v2 or later (see LICENSE).
"""


def classFactory(iface):  # noqa: N802 (QGIS API name)
    from .plugin import SortPlugin
    return SortPlugin(iface)
