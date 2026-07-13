"""Windows runtime preparation for Qt.

Conda-based Python installations may put their own ICU build in the DLL
search context.  Qt expects the Windows ICU exports, so load those libraries
explicitly before importing PyQt6.
"""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path


def prepare_qt_runtime() -> None:
    """Load the Windows ICU runtime before PyQt6 when running on Windows."""
    if sys.platform != "win32":
        return

    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    system_directory = system_root / "System32"

    for library_name in ("icu.dll", "icuuc.dll"):
        library_path = system_directory / library_name
        if not library_path.is_file():
            raise RuntimeError(f"Required Windows ICU library not found: {library_path}")
        ctypes.WinDLL(str(library_path))
