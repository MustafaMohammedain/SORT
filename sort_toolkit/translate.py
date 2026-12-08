# -*- coding: utf-8 -*-
"""Translation helpers. All SORT strings use the "SORT" context."""

import os

from qgis.PyQt.QtCore import QCoreApplication, QTranslator

CONTEXT = "SORT"
_translator = None


def tr(text):
    return QCoreApplication.translate(CONTEXT, text)


def user_locale():
    try:
        from qgis.core import QgsSettings
        value = QgsSettings().value("locale/userLocale", "") or ""
    except Exception:  # noqa: BLE001
        value = ""
    if not value:
        try:
            from qgis.core import QgsApplication
            value = QgsApplication.locale() or ""
        except Exception:  # noqa: BLE001
            value = ""
    return str(value)[:2].lower()


def install_translator(plugin_dir):
    """Load i18n/sort_<lang>.qm if it exists. Only SORT's own context is in
    the file, so QGIS's translations are never shadowed."""
    global _translator
    lang = user_locale()
    path = os.path.join(plugin_dir, "i18n", "sort_%s.qm" % lang)
    if not lang or lang == "en" or not os.path.exists(path):
        return None
    translator = QTranslator()
    if translator.load(path):
        QCoreApplication.installTranslator(translator)
        _translator = translator
        return lang
    return None


def remove_translator():
    global _translator
    if _translator is not None:
        QCoreApplication.removeTranslator(_translator)
        _translator = None
