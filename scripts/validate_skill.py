#!/usr/bin/env python3
"""Thin repo-root delegation shim to .agents/skills/poise-ui/scripts/validate_skill.py."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_TARGET = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "poise-ui" / "scripts" / "validate_skill.py"
_SPEC = importlib.util.spec_from_file_location("poise_ui_validate_skill", _TARGET)
if _SPEC is None or _SPEC.loader is None:
    raise ImportError(f"Unable to load {_TARGET}")
_MODULE = importlib.util.module_from_spec(_SPEC)
sys.modules[__name__] = _MODULE
_SPEC.loader.exec_module(_MODULE)

if __name__ == "__main__":
    sys.exit(_MODULE.main())
