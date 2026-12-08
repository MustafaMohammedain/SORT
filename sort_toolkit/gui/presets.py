# -*- coding: utf-8 -*-
"""Built-in and user presets (JSON files)."""

import glob
import json
import os
import re

from qgis.core import QgsApplication

BUILTIN_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources", "presets")


def user_dir():
    path = os.path.join(QgsApplication.qgisSettingsDirPath(), "sort_toolkit", "presets")
    os.makedirs(path, exist_ok=True)
    return path


def list_presets():
    """[(display name, path, is_builtin)] built-ins first, then user presets."""
    out = []
    for folder, builtin in ((BUILTIN_DIR, True), (user_dir(), False)):
        for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
            try:
                with open(path, encoding="utf-8") as fh:
                    name = json.load(fh).get("name") or os.path.splitext(os.path.basename(path))[0]
            except (OSError, ValueError):
                continue
            out.append((name, path, builtin))
    return out


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(name, spec):
    data = dict(spec)
    data["name"] = name
    slug = re.sub(r"[^\w\- ]+", "", name, flags=re.UNICODE).strip().replace(" ", "_") or "preset"
    path = os.path.join(user_dir(), slug + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return path


def delete(path):
    if os.path.dirname(os.path.abspath(path)) == os.path.abspath(user_dir()):
        os.remove(path)
        return True
    return False
