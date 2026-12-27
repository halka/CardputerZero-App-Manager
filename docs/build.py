#!/usr/bin/env python3
"""Build the Python API documentation (HTML) from the docstrings into docs/api/python/.

Usage: python3 docs/build.py
JavaScript documentation is generated from the JSDoc comments (see "Development" in the README).
The HTML contains local file paths, so do not publish it (it is in .gitignore).
"""
import importlib
import os
import pkgutil
import pydoc
import sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "api", "python")


def main():
    """Turn every module of the cz package into HTML with pydoc."""
    sys.path.insert(0, ROOT)
    import cz

    names = ["cz"] + [f"cz.{m.name}" for m in pkgutil.iter_modules(cz.__path__)]
    os.makedirs(OUT, exist_ok=True)
    os.chdir(OUT)  # pydoc writes into the current folder
    for name in names:
        pydoc.writedoc(importlib.import_module(name))


if __name__ == "__main__":
    main()
