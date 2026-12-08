# -*- coding: utf-8 -*-
"""Order numbers, ranks and ID templates (pure Python).

Template tokens
  {n}        number in the chosen mode (row / rank / dense), e.g. {n:04d}
  {seq}      plain running number in the partition (or overall), ignores ties
  {group}    partition label (group values joined with '_')
  {@FIELD}   value of attribute FIELD, e.g. {@block} or {@block:>3}
  {{ }}      literal braces
"""

import re

_TOKEN = re.compile(r"\{\{|\}\}|\{(@?[^{}:]+)(?::([^{}]*))?\}")
_BUILTIN = ("n", "seq", "group")


class TemplateError(ValueError):
    pass


def assign_numbers(partitions, mode="row", start=1, step=1, restart_per_group=True):
    """Return a list of (record, n, seq, partition) in final order."""
    out = []
    counter = 0           # rows seen in current numbering run
    dense = 0
    last_n = None
    for part in partitions:
        if restart_per_group:
            counter = 0
            dense = 0
            last_n = None
        for i, rec in enumerate(part.records):
            tie = part.ties[i] if i < len(part.ties) else False
            if mode == "row":
                n = start + step * counter
            elif mode == "competition":
                n = last_n if (tie and last_n is not None) else start + step * counter
            elif mode == "dense":
                if not (tie and last_n is not None):
                    dense += 1
                n = start + step * (dense - 1)
            else:
                raise ValueError("Unknown numbering mode: %s" % mode)
            seq = start + step * counter
            counter += 1
            last_n = n
            out.append((rec, n, seq, part))
    return out


def group_label(group_key):
    if group_key is None:
        return ""
    return "_".join("" if v is None else str(v) for v in group_key)


def template_fields(template):
    """Attribute names used by a template ({@FIELD})."""
    names = []
    for m in _TOKEN.finditer(template or ""):
        name = m.group(1)
        if name and name.startswith("@"):
            names.append(name[1:])
    return names


def validate_template(template, available_fields=None):
    """Return a list of problems (empty list = valid)."""
    problems = []
    if not template:
        return problems
    stripped = _TOKEN.sub("", template)
    if "{" in stripped or "}" in stripped:
        problems.append("Unbalanced '{' or '}' (use {{ and }} for literal braces)")
    for m in _TOKEN.finditer(template):
        name = m.group(1)
        if name is None:
            continue
        if name.startswith("@"):
            if available_fields is not None and name[1:] not in available_fields:
                problems.append("Unknown field: %s" % name[1:])
        elif name not in _BUILTIN:
            problems.append("Unknown token {%s} (use {n}, {seq}, {group} or {@FIELD})" % name)
        spec = m.group(2)
        if spec and name in ("n", "seq"):
            try:
                format(1, spec)
            except ValueError:
                problems.append("Invalid format '%s' for {%s}" % (spec, name))
    return problems


def format_template(template, n, seq, group="", attrs=None):
    attrs = attrs or {}

    def repl(m):
        whole = m.group(0)
        if whole == "{{":
            return "{"
        if whole == "}}":
            return "}"
        name, spec = m.group(1), m.group(2) or ""
        if name == "n":
            value = n
        elif name == "seq":
            value = seq
        elif name == "group":
            value = group
        elif name.startswith("@"):
            value = attrs.get(name[1:])
            if value is None:
                value = ""
        else:
            raise TemplateError("Unknown token {%s}" % name)
        try:
            return format(value, spec)
        except (ValueError, TypeError):
            return str(value)

    return _TOKEN.sub(repl, template)
