# -*- coding: utf-8 -*-
"""Package the plugin as dist/sort_toolkit-<version>.zip for plugins.qgis.org
or 'Install from ZIP'. The ZIP holds one top folder named like the package."""

import configparser
import os
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = "sort_toolkit"
SKIP_DIRS = {"__pycache__", ".pytest_cache"}
SKIP_EXT = {".pyc", ".pyo", ".ts"}


def main():
    meta = configparser.ConfigParser()
    meta.read(os.path.join(ROOT, PKG, "metadata.txt"), encoding="utf-8")
    version = meta["general"]["version"]
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    out = os.path.join(dist, "%s-%s.zip" % (PKG, version))
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, dirs, files in os.walk(os.path.join(ROOT, PKG)):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if os.path.splitext(name)[1] in SKIP_EXT:
                    continue
                path = os.path.join(folder, name)
                zf.write(path, os.path.relpath(path, ROOT))
                count += 1
    print("%s (%d files)" % (out, count))


if __name__ == "__main__":
    main()
