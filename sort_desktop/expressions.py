# -*- coding: utf-8 -*-
"""Expressions for SORT Desktop: a QGIS-style subset, without QGIS.

Syntax (same as the QGIS Field Calculator for the parts supported):
  "field name"            field value (bare names work too: block, name)
  'text'                  string ('' inside for a quote)
  12, 3.5, TRUE, FALSE, NULL
  + - * / // % ^          arithmetic       ||  text concatenation
  = <> != < > <= >=       comparison       IS [NOT] NULL, [NOT] IN (...), [NOT] LIKE / ILIKE
  AND OR NOT              three-valued logic (NULL aware)
  CASE WHEN ... THEN ... [ELSE ...] END
  $id $area $length $perimeter $x $y   (planar, in the layer CRS)
  functions: see FUNCTIONS below (upper, lower, substr, left, right, concat,
  coalesce, if, round, to_int, regexp_substr, ...)

Arithmetic and comparisons with NULL give NULL, as in QGIS.
"""

import datetime
import math
import re


class ExpressionError(ValueError):
    pass


# ----------------------------------------------------------------------------
# tokenizer
# ----------------------------------------------------------------------------
_KEYWORDS = {"AND", "OR", "NOT", "IS", "IN", "LIKE", "ILIKE", "CASE", "WHEN", "THEN",
             "ELSE", "END", "NULL", "TRUE", "FALSE"}
_OPS = ["||", "<>", "!=", "<=", ">=", "//", "=", "<", ">", "+", "-", "*", "/", "%", "^",
        "(", ")", ","]
_NUMBER = re.compile(r"\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?")
_IDENT = re.compile(r"[A-Za-z_À-￿][\wÀ-￿]*")


class _Tok:
    __slots__ = ("kind", "value", "pos")

    def __init__(self, kind, value, pos):
        self.kind, self.value, self.pos = kind, value, pos

    def __repr__(self):
        return "%s:%r" % (self.kind, self.value)


def tokenize(text):
    toks, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "'":
            j, buf = i + 1, []
            while True:
                if j >= n:
                    raise ExpressionError("Unclosed text quote at position %d" % (i + 1))
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    break
                if text[j] == "\\" and j + 1 < n:
                    buf.append({"n": "\n", "t": "\t"}.get(text[j + 1], text[j + 1]))
                    j += 2
                    continue
                buf.append(text[j])
                j += 1
            toks.append(_Tok("str", "".join(buf), i))
            i = j + 1
            continue
        if ch == '"':
            j = text.find('"', i + 1)
            if j < 0:
                raise ExpressionError("Unclosed field quote at position %d" % (i + 1))
            toks.append(_Tok("field", text[i + 1:j], i))
            i = j + 1
            continue
        if ch == "$" or ch == "@":
            m = _IDENT.match(text, i + 1)
            if not m:
                raise ExpressionError("Bad variable at position %d" % (i + 1))
            toks.append(_Tok("var", ch + m.group(0).lower(), i))
            i = m.end()
            continue
        m = _NUMBER.match(text, i)
        if m and (ch.isdigit() or ch == "."):
            s = m.group(0)
            toks.append(_Tok("num", float(s) if any(c in s for c in ".eE") else int(s), i))
            i = m.end()
            continue
        m = _IDENT.match(text, i)
        if m:
            word = m.group(0)
            if word.upper() in _KEYWORDS:
                toks.append(_Tok("kw", word.upper(), i))
            else:
                toks.append(_Tok("name", word, i))
            i = m.end()
            continue
        for op in _OPS:
            if text.startswith(op, i):
                toks.append(_Tok("op", op, i))
                i += len(op)
                break
        else:
            raise ExpressionError("Unexpected character %r at position %d" % (ch, i + 1))
    toks.append(_Tok("end", None, n))
    return toks


# ----------------------------------------------------------------------------
# parser (precedence climbing) -> nested tuples
# ----------------------------------------------------------------------------
class _Parser:
    def __init__(self, text):
        self.toks = tokenize(text)
        self.i = 0

    def peek(self, k=0):
        return self.toks[self.i + k]

    def next(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def accept(self, kind, value=None):
        t = self.peek()
        if t.kind == kind and (value is None or t.value == value):
            self.i += 1
            return t
        return None

    def expect(self, kind, value=None):
        t = self.accept(kind, value)
        if t is None:
            got = self.peek()
            want = value or kind
            raise ExpressionError("Expected %s at position %d, found %s"
                                  % (want, got.pos + 1, got.value if got.value is not None else "end"))
        return t

    def parse(self):
        if self.peek().kind == "end":
            raise ExpressionError("Expression is empty")
        node = self.or_()
        if self.peek().kind != "end":
            t = self.peek()
            raise ExpressionError("Unexpected %r at position %d" % (t.value, t.pos + 1))
        return node

    def or_(self):
        node = self.and_()
        while self.accept("kw", "OR"):
            node = ("or", node, self.and_())
        return node

    def and_(self):
        node = self.not_()
        while self.accept("kw", "AND"):
            node = ("and", node, self.not_())
        return node

    def not_(self):
        if self.accept("kw", "NOT"):
            return ("not", self.not_())
        return self.comparison()

    def comparison(self):
        node = self.concat()
        while True:
            t = self.peek()
            if t.kind == "op" and t.value in ("=", "<>", "!=", "<", ">", "<=", ">="):
                self.next()
                op = "<>" if t.value == "!=" else t.value
                node = ("cmp", op, node, self.concat())
            elif t.kind == "kw" and t.value == "IS":
                self.next()
                neg = bool(self.accept("kw", "NOT"))
                if self.accept("kw", "NULL"):
                    node = ("isnull", node, neg)
                else:
                    node = ("is", node, self.concat(), neg)
            elif t.kind == "kw" and t.value in ("IN", "LIKE", "ILIKE") or (
                    t.kind == "kw" and t.value == "NOT" and self.peek(1).kind == "kw"
                    and self.peek(1).value in ("IN", "LIKE", "ILIKE")):
                neg = bool(self.accept("kw", "NOT"))
                kw = self.next().value
                if kw == "IN":
                    self.expect("op", "(")
                    items = [self.or_()]
                    while self.accept("op", ","):
                        items.append(self.or_())
                    self.expect("op", ")")
                    node = ("in", node, items, neg)
                else:
                    node = ("like", node, self.concat(), kw == "ILIKE", neg)
            else:
                return node

    def concat(self):
        node = self.additive()
        while self.accept("op", "||"):
            node = ("concat", node, self.additive())
        return node

    def additive(self):
        node = self.term()
        while True:
            t = self.peek()
            if t.kind == "op" and t.value in ("+", "-"):
                self.next()
                node = ("arith", t.value, node, self.term())
            else:
                return node

    def term(self):
        node = self.power()
        while True:
            t = self.peek()
            if t.kind == "op" and t.value in ("*", "/", "//", "%"):
                self.next()
                node = ("arith", t.value, node, self.power())
            else:
                return node

    def power(self):
        node = self.unary()
        if self.accept("op", "^"):
            return ("arith", "^", node, self.power())
        return node

    def unary(self):
        if self.accept("op", "-"):
            return ("neg", self.unary())
        if self.accept("op", "+"):
            return self.unary()
        return self.atom()

    def atom(self):
        t = self.next()
        if t.kind == "num" or t.kind == "str":
            return ("lit", t.value)
        if t.kind == "kw":
            if t.value == "NULL":
                return ("lit", None)
            if t.value == "TRUE":
                return ("lit", True)
            if t.value == "FALSE":
                return ("lit", False)
            if t.value == "CASE":
                return self.case()
            raise ExpressionError("Unexpected %s at position %d" % (t.value, t.pos + 1))
        if t.kind == "field":
            return ("field", t.value)
        if t.kind == "var":
            return ("var", t.value)
        if t.kind == "name":
            if self.accept("op", "("):
                args = []
                if not self.accept("op", ")"):
                    args.append(self.or_())
                    while self.accept("op", ","):
                        args.append(self.or_())
                    self.expect("op", ")")
                name = t.value.lower()
                if name not in FUNCTIONS:
                    raise ExpressionError("Unknown function: %s" % t.value)
                lo, hi = FUNCTIONS[name][1], FUNCTIONS[name][2]
                if len(args) < lo or (hi is not None and len(args) > hi):
                    raise ExpressionError("%s() takes %s argument(s)" % (
                        name, lo if lo == hi else "%d to %s" % (lo, "any" if hi is None else hi)))
                return ("call", name, args)
            return ("field", t.value)
        if t.kind == "op" and t.value == "(":
            node = self.or_()
            self.expect("op", ")")
            return node
        raise ExpressionError("Unexpected %s at position %d"
                              % (t.value if t.value is not None else "end", t.pos + 1))

    def case(self):
        whens = []
        while self.accept("kw", "WHEN"):
            cond = self.or_()
            self.expect("kw", "THEN")
            whens.append((cond, self.or_()))
        if not whens:
            raise ExpressionError("CASE needs at least one WHEN")
        other = self.or_() if self.accept("kw", "ELSE") else ("lit", None)
        self.expect("kw", "END")
        return ("case", whens, other)


# ----------------------------------------------------------------------------
# functions
# ----------------------------------------------------------------------------
def _s(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v)) if abs(v) < 1e15 else repr(v)
    return str(v)


def _num(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    try:
        s = str(v).strip()
        return int(s) if re.fullmatch(r"[+-]?\d+", s) else float(s)
    except ValueError:
        raise ExpressionError("Cannot convert %r to a number" % v)


def _nullsafe(fn):
    def wrapper(*args):
        if any(a is None for a in args):
            return None
        return fn(*args)
    return wrapper


def _substr(s, start, length=None):
    if s is None or start is None:
        return None
    s = _s(s)
    start = int(_num(start))
    if start > 0:
        i = start - 1
    elif start < 0:
        i = max(0, len(s) + start)
    else:
        i = 0
    if length is None:
        return s[i:]
    length = int(_num(length))
    return s[i:i + length] if length >= 0 else s[i:len(s) + length]


def _round(x, places=0):
    if x is None:
        return None
    places = int(_num(places or 0))
    v = float(_num(x))
    factor = 10 ** places
    r = math.floor(abs(v) * factor + 0.5) / factor  # half away from zero, like QGIS
    r = math.copysign(r, v)
    return int(r) if places <= 0 else r


def _to_int(x):
    if x is None:
        return None
    v = _num(x)
    return int(round(v)) if isinstance(v, float) else int(v)


def _to_date(x):
    if x is None:
        return None
    if isinstance(x, datetime.datetime):
        return x.date()
    if isinstance(x, datetime.date):
        return x
    return datetime.date.fromisoformat(str(x)[:10])


def _date_part(part):
    def f(x):
        if x is None:
            return None
        d = x if isinstance(x, (datetime.date, datetime.datetime)) else _to_date(x)
        return getattr(d, part)
    return f


def _regexp_substr(s, pattern):
    if s is None or pattern is None:
        return None
    m = re.search(pattern, _s(s))
    if not m:
        return ""
    return m.group(1) if m.groups() else m.group(0)


def _pad(left):
    def f(s, length, fill=" "):
        if s is None or length is None:
            return None
        s, length, fill = _s(s), int(_num(length)), _s(fill) or " "
        if len(s) >= length:
            return s[:length]
        pad = (fill * length)[:length - len(s)]
        return pad + s if left else s + pad
    return f


def _min(*args):
    vals = [_num(a) for a in args if a is not None]
    return min(vals) if vals else None


def _max(*args):
    vals = [_num(a) for a in args if a is not None]
    return max(vals) if vals else None


# name -> (callable, min args, max args or None, lazy)
FUNCTIONS = {
    "upper": (_nullsafe(lambda s: _s(s).upper()), 1, 1),
    "lower": (_nullsafe(lambda s: _s(s).lower()), 1, 1),
    "title": (_nullsafe(lambda s: _s(s).title()), 1, 1),
    "trim": (_nullsafe(lambda s: _s(s).strip()), 1, 1),
    "length": (_nullsafe(lambda s: len(_s(s))), 1, 1),
    "char_length": (_nullsafe(lambda s: len(_s(s))), 1, 1),
    "substr": (_substr, 2, 3),
    "left": (_nullsafe(lambda s, n: _s(s)[:max(0, int(_num(n)))]), 2, 2),
    "right": (_nullsafe(lambda s, n: _s(s)[-int(_num(n)):] if int(_num(n)) > 0 else ""), 2, 2),
    "concat": (lambda *a: "".join(_s(x) for x in a if x is not None), 0, None),
    "coalesce": (lambda *a: next((x for x in a if x is not None), None), 1, None),
    "nullif": (lambda a, b: None if a == b else a, 2, 2),
    "replace": (_nullsafe(lambda s, a, b: _s(s).replace(_s(a), _s(b))), 3, 3),
    "regexp_replace": (_nullsafe(lambda s, p, r: re.sub(_s(p), _s(r).replace("\\\\", "\\"), _s(s))), 3, 3),
    "regexp_substr": (_regexp_substr, 2, 2),
    "regexp_match": (_nullsafe(lambda s, p: (re.search(_s(p), _s(s)).start() + 1)
                               if re.search(_s(p), _s(s)) else 0), 2, 2),
    "strpos": (_nullsafe(lambda s, t: _s(s).find(_s(t)) + 1), 2, 2),
    "lpad": (_pad(True), 2, 3),
    "rpad": (_pad(False), 2, 3),
    "to_int": (_to_int, 1, 1),
    "to_real": (lambda x: None if x is None else float(_num(x)), 1, 1),
    "to_string": (_s, 1, 1),
    "to_date": (_to_date, 1, 1),
    "year": (_date_part("year"), 1, 1),
    "month": (_date_part("month"), 1, 1),
    "day": (_date_part("day"), 1, 1),
    "round": (_round, 1, 2),
    "abs": (_nullsafe(lambda x: abs(_num(x))), 1, 1),
    "floor": (_nullsafe(lambda x: math.floor(_num(x))), 1, 1),
    "ceil": (_nullsafe(lambda x: math.ceil(_num(x))), 1, 1),
    "sqrt": (_nullsafe(lambda x: math.sqrt(_num(x))), 1, 1),
    "power": (_nullsafe(lambda x, y: _num(x) ** _num(y)), 2, 2),
    "ln": (_nullsafe(lambda x: math.log(_num(x))), 1, 1),
    "log10": (_nullsafe(lambda x: math.log10(_num(x))), 1, 1),
    "pi": (lambda: math.pi, 0, 0),
    "min": (_min, 1, None),
    "max": (_max, 1, None),
    "if": (None, 3, 3),  # lazy, handled by the evaluator
}
FUNCTIONS = {k: (v[0], v[1], v[2]) for k, v in FUNCTIONS.items()}

VARIABLES = ("$id", "$area", "$length", "$perimeter", "$x", "$y", "@row_number")


# ----------------------------------------------------------------------------
# evaluation
# ----------------------------------------------------------------------------
def _truth(v):
    """QGIS-style truth: None stays None, numbers/strings by value."""
    if v is None:
        return None
    if isinstance(v, str):
        return v != "" and v.lower() not in ("false", "0")
    return bool(v)


def _compare(op, a, b):
    if a is None or b is None:
        return None
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, str):
        try:
            b = _num(b)
        except ExpressionError:
            a = _s(a)
    elif isinstance(b, (int, float)) and not isinstance(b, bool) and isinstance(a, str):
        try:
            a = _num(a)
        except ExpressionError:
            b = _s(b)
    try:
        if op == "=":
            return a == b
        if op == "<>":
            return a != b
        if op == "<":
            return a < b
        if op == ">":
            return a > b
        if op == "<=":
            return a <= b
        return a >= b
    except TypeError:
        return _compare(op, _s(a), _s(b))


def _like(value, pattern, nocase):
    rx = "".join(".*" if c == "%" else "." if c == "_" else re.escape(c) for c in pattern)
    return re.fullmatch(rx, value, re.IGNORECASE | re.DOTALL if nocase else re.DOTALL) is not None


class Expression:
    """Parse once, evaluate per feature.

    referenced_fields: names used as fields (checked against the layer).
    needs_geometry: True when $area, $x, ... are used.
    """

    def __init__(self, text):
        self.text = text
        self.tree = _Parser(text).parse()
        self.referenced_fields = []
        self.needs_geometry = False
        self._scan(self.tree)

    def _scan(self, node):
        if not isinstance(node, tuple):
            return
        kind = node[0]
        if kind == "field":
            if node[1] not in self.referenced_fields:
                self.referenced_fields.append(node[1])
            return
        if kind == "var":
            if node[1] not in VARIABLES:
                raise ExpressionError("Unknown variable %s (supported: %s)"
                                      % (node[1], ", ".join(VARIABLES)))
            if node[1] not in ("$id", "@row_number"):
                self.needs_geometry = True
            return
        for part in node[1:]:
            if isinstance(part, tuple):
                self._scan(part)
            elif isinstance(part, list):
                for p in part:
                    if isinstance(p, tuple) and p and isinstance(p[0], tuple):
                        for q in p:
                            self._scan(q)
                    else:
                        self._scan(p)

    def check_fields(self, available):
        """Raise ExpressionError for unknown field names."""
        lookup = {f.lower(): f for f in available}
        for name in self.referenced_fields:
            if name not in available and name.lower() not in lookup:
                raise ExpressionError("Field '%s' not found" % name)

    def evaluate(self, ctx):
        """ctx: dict with 'attrs' (dict), 'fid', 'geom' (shapely or None),
        'row_number'."""
        return self._eval(self.tree, ctx)

    def _eval(self, node, ctx):
        kind = node[0]
        if kind == "lit":
            return node[1]
        if kind == "field":
            attrs = ctx["attrs"]
            name = node[1]
            if name in attrs:
                return attrs[name]
            low = name.lower()
            for k, v in attrs.items():
                if k.lower() == low:
                    return v
            raise ExpressionError("Field '%s' not found" % name)
        if kind == "var":
            return _variable(node[1], ctx)
        if kind == "neg":
            v = self._eval(node[1], ctx)
            return None if v is None else -_num(v)
        if kind == "arith":
            a = self._eval(node[2], ctx)
            b = self._eval(node[3], ctx)
            if a is None or b is None:
                return None
            op = node[1]
            if op == "+" and isinstance(a, str) and isinstance(b, str):
                return a + b
            a, b = _num(a), _num(b)
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "^":
                return a ** b
            if b == 0:
                return None
            if op == "/":
                return a / b
            if op == "//":
                return a // b
            return math.fmod(a, b) if isinstance(a, float) or isinstance(b, float) else (
                a - b * int(a / b))
        if kind == "concat":
            a = self._eval(node[1], ctx)
            b = self._eval(node[2], ctx)
            if a is None or b is None:
                return None
            return _s(a) + _s(b)
        if kind == "cmp":
            return _compare(node[1], self._eval(node[2], ctx), self._eval(node[3], ctx))
        if kind == "isnull":
            v = self._eval(node[1], ctx)
            return (v is not None) if node[2] else (v is None)
        if kind == "is":
            a = self._eval(node[1], ctx)
            b = self._eval(node[2], ctx)
            same = (a is None and b is None) or (a is not None and b is not None and _compare("=", a, b))
            return not same if node[3] else bool(same)
        if kind == "in":
            v = self._eval(node[1], ctx)
            if v is None:
                return None
            hit = any(_compare("=", v, self._eval(it, ctx)) for it in node[2])
            return (not hit) if node[3] else hit
        if kind == "like":
            v = self._eval(node[1], ctx)
            p = self._eval(node[2], ctx)
            if v is None or p is None:
                return None
            hit = _like(_s(v), _s(p), node[3])
            return (not hit) if node[4] else hit
        if kind == "not":
            v = _truth(self._eval(node[1], ctx))
            return None if v is None else not v
        if kind == "and":
            a = _truth(self._eval(node[1], ctx))
            if a is False:
                return False
            b = _truth(self._eval(node[2], ctx))
            if b is False:
                return False
            return None if (a is None or b is None) else True
        if kind == "or":
            a = _truth(self._eval(node[1], ctx))
            if a is True:
                return True
            b = _truth(self._eval(node[2], ctx))
            if b is True:
                return True
            return None if (a is None or b is None) else False
        if kind == "case":
            for cond, value in node[1]:
                if _truth(self._eval(cond, ctx)):
                    return self._eval(value, ctx)
            return self._eval(node[2], ctx)
        if kind == "call":
            name, args = node[1], node[2]
            if name == "if":
                return self._eval(args[1] if _truth(self._eval(args[0], ctx)) else args[2], ctx)
            fn = FUNCTIONS[name][0]
            try:
                return fn(*[self._eval(a, ctx) for a in args])
            except ExpressionError:
                raise
            except (ValueError, TypeError, ZeroDivisionError, OverflowError, re.error) as e:
                raise ExpressionError("%s(): %s" % (name, e))
        raise ExpressionError("Cannot evaluate %r" % (kind,))


def _variable(name, ctx):
    if name == "$id":
        return ctx.get("fid")
    if name == "@row_number":
        return ctx.get("row_number")
    g = ctx.get("geom")
    if g is None or g.is_empty:
        return None
    if name == "$area":
        return g.area if g.geom_type.endswith("Polygon") else None
    if name == "$perimeter":
        return g.length if g.geom_type.endswith("Polygon") else None
    if name == "$length":
        return g.length if "LineString" in g.geom_type else None
    if name in ("$x", "$y"):
        c = g.centroid
        if c.is_empty:
            return None
        return c.x if name == "$x" else c.y
    return None


def validate(text, fields=None):
    """Return an error message, or '' when the expression is valid."""
    try:
        e = Expression(text)
        if fields is not None:
            e.check_fields(fields)
    except ExpressionError as err:
        return str(err)
    return ""
