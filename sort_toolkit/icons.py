# -*- coding: utf-8 -*-
import os

from qgis.PyQt.QtGui import QIcon

ICON_DIR = os.path.join(os.path.dirname(__file__), "resources")


def icon_path(name="sort.svg"):
    return os.path.join(ICON_DIR, name)


def plugin_icon():
    return QIcon(icon_path("sort.svg"))
