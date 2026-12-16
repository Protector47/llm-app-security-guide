#!/usr/bin/env python3
"""Validate controls/*.yaml. Thin wrapper over llmguardref.catalog."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from llmguardref.catalog import main, validate  # noqa: E402,F401

if __name__ == "__main__":
    sys.exit(main(["--root", str(ROOT), *sys.argv[1:]]))
