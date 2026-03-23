from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def find_vina() -> str:
    candidates = []
    env_vina = os.environ.get("VINA_EXE")
    if env_vina:
        candidates.append(env_vina)
    which_vina = shutil.which("vina")
    if which_vina:
        candidates.append(which_vina)
    desktop = Path.home() / "Desktop"
    if desktop.exists():
        for candidate in desktop.rglob("vina.exe"):
            candidates.append(str(candidate))
    for candidate in candidates:
        if Path(candidate).is_file():
            return str(Path(candidate).resolve())
    return ""


def check_python_module(name: str) -> tuple[bool, str]:
    try:
        module = __import__(name)
        return True, getattr(module, "__file__", "")
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def main() -> int:
    rows = []
    for exe in ("obabel", "pymol"):
        rows.append((exe, shutil.which(exe) or "MISSING"))
    rows.append(("vina", find_vina() or "MISSING"))

    for module in ("meeko", "rdkit", "requests", "pymol2", "PIL"):
        ok, detail = check_python_module(module)
        rows.append((f"python:{module}", detail if ok else f"MISSING ({detail})"))

    print(f"python: {sys.executable}")
    for key, value in rows:
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
