# -*- coding: utf-8 -*-
"""Load, open and unload the plugin like QGIS does."""

from qgis.core import QgsApplication
from qgis.gui import QgsMapCanvas
from qgis.PyQt.QtWidgets import QMainWindow


class LifecycleIface:
    def __init__(self):
        self.window = QMainWindow()
        self.canvas = QgsMapCanvas()
        self.toolbar, self.menu, self.docks = [], [], []

    def mainWindow(self):  # noqa: N802
        return self.window

    def mapCanvas(self):  # noqa: N802
        return self.canvas

    def messageBar(self):  # noqa: N802
        return None

    def addVectorToolBarIcon(self, a):  # noqa: N802
        self.toolbar.append(a)

    def removeVectorToolBarIcon(self, a):  # noqa: N802
        self.toolbar.remove(a)

    def addPluginToVectorMenu(self, name, a):  # noqa: N802
        self.menu.append(a)

    def removePluginVectorMenu(self, name, a):  # noqa: N802
        self.menu.remove(a)

    def addDockWidget(self, area, dock):  # noqa: N802
        self.window.addDockWidget(area, dock)
        self.docks.append(dock)

    def removeDockWidget(self, dock):  # noqa: N802
        self.window.removeDockWidget(dock)
        self.docks.remove(dock)


def test_load_open_unload():
    import sort_toolkit
    iface = LifecycleIface()
    plugin = sort_toolkit.classFactory(iface)
    plugin.initGui()
    registry = QgsApplication.processingRegistry()
    assert registry.providerById("sort") is not None
    assert len(iface.toolbar) == 1 and len(iface.menu) == 1
    plugin.action.setChecked(True)          # opens the dock
    assert plugin.dock is not None and len(iface.docks) == 1
    plugin.action.setChecked(False)
    plugin.unload()
    assert registry.providerById("sort") is None
    assert not iface.toolbar and not iface.menu and not iface.docks
