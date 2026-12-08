# -*- coding: utf-8 -*-
"""SORT plugin entry point: menu, toolbar, dock and Processing provider."""

import os

from qgis.core import QgsApplication
from qgis.PyQt.QtCore import Qt

try:  # Qt6 (QGIS 4): QAction lives in QtGui
    from qgis.PyQt.QtGui import QAction
except ImportError:  # Qt5 (QGIS 3)
    from qgis.PyQt.QtWidgets import QAction

from . import icons
from .translate import install_translator, remove_translator, tr

PLUGIN_DIR = os.path.dirname(__file__)


class SortPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.dock = None
        self.action = None
        self.provider = None
        install_translator(PLUGIN_DIR)

    def initProcessing(self):  # noqa: N802 (QGIS API name)
        from .processing.provider import SortProvider
        self.provider = SortProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):  # noqa: N802
        self.initProcessing()
        self.action = QAction(icons.plugin_icon(), tr("SORT – feature ordering"),
                              self.iface.mainWindow())
        self.action.setObjectName("sortToolkitAction")
        self.action.setCheckable(True)
        self.action.setToolTip(tr("Sort, number and sequence features"))
        self.action.toggled.connect(self.toggle_dock)
        self.iface.addVectorToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu(tr("&SORT"), self.action)

    def toggle_dock(self, visible):
        if visible and self.dock is None:
            from .gui.dock import SortDock
            self.dock = SortDock(self.iface, self.iface.mainWindow())
            self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock)
            self.dock.visibilityChanged.connect(self._dock_visibility)
        if self.dock is not None:
            self.dock.setVisible(visible)

    def _dock_visibility(self, visible):
        if self.action is not None and self.action.isChecked() != visible:
            self.action.blockSignals(True)
            self.action.setChecked(visible)
            self.action.blockSignals(False)

    def unload(self):
        if self.dock is not None:
            self.dock.remove_preview()
            self.iface.removeDockWidget(self.dock)
            self.dock.deleteLater()
            self.dock = None
        if self.action is not None:
            self.iface.removeVectorToolBarIcon(self.action)
            self.iface.removePluginVectorMenu(tr("&SORT"), self.action)
            self.action = None
        if self.provider is not None:
            QgsApplication.processingRegistry().removeProvider(self.provider)
            self.provider = None
        remove_translator()
