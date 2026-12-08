# -*- coding: utf-8 -*-
"""Value and text sort keys for SORT.

Pure Python. Qt's ``QCollator`` is used for locale-aware text sorting when
it can be imported; otherwise a natural, case-insensitive key is used.

Every key returned here is a tuple whose first element ranks the value type,
so values of different types never get compared directly (no TypeError on
mixed columns).
"""

import datetime
import re
import unicodedata

TEXT_MODES = ("binary", "nocase", "natural", "locale")

# Type ranks: numbers < dates < text < anything else
_RANK_NUMBER = 0
_RANK_DATE = 1
_RANK_TEXT = 2
_RANK_OTHER = 3

_DIGITS = re.compile(r"(\d+)")


def natural_key(text):
    """Split text into digit and non-digit chunks: 'a10' > 'a9'.

    Text chunks are case-folded. The original string is appended as the last
    element so 'a01' and 'a1' still have a stable, distinct order.
    """
    parts = []
    for chunk in _DIGITS.split(text):
        if not chunk:
            continue
        if chunk.isdigit():
            parts.append((0, int(chunk), ""))
        else:
            parts.append((1, 0, chunk.casefold()))
    return (tuple(parts), text)


def _strip_accents(text):
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


class _QtCollatorKey:
    """Wraps QCollator.sortKey so that keys are plain comparable objects."""

    def __init__(self, locale_name, numeric=True, case_sensitive=False):
        QCollator, QLocale, Qt = _import_qt_collation()
        if QCollator is None:
            raise ImportError("QCollator not available")
        self._collator = QCollator(QLocale(locale_name) if locale_name else QLocale())
        self._collator.setNumericMode(bool(numeric))
        sensitivity = (Qt.CaseSensitivity.CaseSensitive if case_sensitive
                       else Qt.CaseSensitivity.CaseInsensitive)
        self._collator.setCaseSensitivity(sensitivity)
        self._cache = {}

    def __call__(self, text):
        key = self._cache.get(text)
        if key is None:
            # QCollatorSortKey supports < via compare(); wrap it.
            key = _CollatorKey(self._collator.sortKey(text), text)
            self._cache[text] = key
        return key


class _CollatorKey:
    __slots__ = ("_key", "_text")

    def __init__(self, qt_key, text):
        self._key = qt_key
        self._text = text

    def _cmp(self, other):
        result = self._key.compare(other._key)
        if result == 0:
            # deterministic tie-break on the raw text
            return (self._text > other._text) - (self._text < other._text)
        return result

    def __lt__(self, other):
        return self._cmp(other) < 0

    def __gt__(self, other):
        return self._cmp(other) > 0

    def __le__(self, other):
        return self._cmp(other) <= 0

    def __ge__(self, other):
        return self._cmp(other) >= 0

    def __eq__(self, other):
        return isinstance(other, _CollatorKey) and self._cmp(other) == 0

    def __hash__(self):
        return hash(self._text)


def _import_qt_collation():
    for module in ("qgis.PyQt.QtCore", "PyQt6.QtCore", "PyQt5.QtCore", "PySide6.QtCore"):
        try:
            mod = __import__(module, fromlist=["QCollator", "QLocale", "Qt"])
            return mod.QCollator, mod.QLocale, mod.Qt
        except Exception:  # noqa: BLE001 - any import problem means "not available"
            continue
    return None, None, None


def qt_collation_available():
    return _import_qt_collation()[0] is not None


def make_text_key(mode="natural", locale_name=None):
    """Return a function str -> comparable key for the given text mode.

    binary  : Unicode code-point order (Python default)
    nocase  : case-insensitive and accent-insensitive
    natural : case-insensitive, numbers inside text compared as numbers
    locale  : language rules via QCollator (e.g. 'ar', 'en'), numeric aware;
              falls back to 'natural' when QCollator is not available
    """
    if mode == "binary":
        return lambda s: s
    if mode == "nocase":
        return lambda s: (_strip_accents(s).casefold(), s)
    if mode == "locale":
        try:
            return _QtCollatorKey(locale_name or "", numeric=True)
        except Exception:  # noqa: BLE001
            return natural_key
    return natural_key


def value_key(value, text_key):
    """Comparable, type-ranked key for a non-null value."""
    if isinstance(value, bool):
        return (_RANK_NUMBER, int(value))
    if isinstance(value, (int, float)):
        return (_RANK_NUMBER, value)
    if isinstance(value, datetime.datetime):
        if value.tzinfo is not None:
            value = value.astimezone(datetime.timezone.utc).replace(tzinfo=None)
        return (_RANK_DATE, value)
    if isinstance(value, datetime.date):
        return (_RANK_DATE, datetime.datetime(value.year, value.month, value.day))
    if isinstance(value, datetime.time):
        return (_RANK_DATE, datetime.datetime(1, 1, 1, value.hour, value.minute,
                                              value.second, value.microsecond))
    if isinstance(value, str):
        return (_RANK_TEXT, text_key(value))
    return (_RANK_OTHER, str(value))


def is_null(value):
    if value is None:
        return True
    if isinstance(value, float) and value != value:  # NaN
        return True
    return False
