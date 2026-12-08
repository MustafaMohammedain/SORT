# -*- coding: utf-8 -*-
"""Non-destructive actions: drawing order, attribute-table sort, selection."""

from qgis.core import QgsExpression, QgsFeatureRequest
from qgis.PyQt.QtCore import Qt


def set_rendering_order(layer, field_name, ascending=True):
    """Draw features in SORT order (Symbology > Control feature rendering order)."""
    renderer = layer.renderer()
    if renderer is None:
        return False
    clause = QgsFeatureRequest.OrderByClause(QgsExpression.quotedColumnRef(field_name),
                                             ascending)
    renderer.setOrderBy(QgsFeatureRequest.OrderBy([clause]))
    renderer.setOrderByEnabled(True)
    layer.triggerRepaint()
    return True


def set_attribute_table_sort(layer, field_name, ascending=True):
    """Make the attribute table open sorted by the SORT field."""
    config = layer.attributeTableConfig()
    config.setSortExpression(QgsExpression.quotedColumnRef(field_name))
    config.setSortOrder(Qt.SortOrder.AscendingOrder if ascending else Qt.SortOrder.DescendingOrder)
    layer.setAttributeTableConfig(config)
    return True


def select_first(layer, outcome, count=None, percent=None):
    """Select the first N features (or the first N percent) of the order."""
    fids = outcome.fids_in_order
    if percent is not None:
        count = int(round(len(fids) * percent / 100.0))
    count = max(0, min(len(fids), count or 0))
    layer.selectByIds(fids[:count])
    return count
