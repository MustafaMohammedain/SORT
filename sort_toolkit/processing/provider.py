# -*- coding: utf-8 -*-
from qgis.core import QgsProcessingProvider

from .. import icons
from .algorithms import SequencePathAlgorithm, SortFeaturesAlgorithm, SpatialOrderAlgorithm


class SortProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        for alg in (SortFeaturesAlgorithm(), SpatialOrderAlgorithm(), SequencePathAlgorithm()):
            self.addAlgorithm(alg)

    def id(self):
        return "sort"

    def name(self):
        return "SORT"

    def longName(self):
        return "SORT – Spatial Ordering & Ranking Toolkit"

    def icon(self):
        return icons.plugin_icon()
