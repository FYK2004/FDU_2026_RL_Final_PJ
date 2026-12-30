"""Small JSON helpers shared by the experiment scripts and the plotter."""

from __future__ import annotations

import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

DEFAULT_OUT_DIR = Path(__file__).resolve().parents[1] / "results"


def configure_console() -> None:
    """Avoid garbled Chinese paths in Windows consoles with a GBK code page."""

    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def ensure_dirs(out_dir: str | Path) -> tuple[Path, Path]:
    out_path = Path(out_dir)
    figures = out_path / "figures"
    out_path.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    return out_path, figures


def environment_info() -> dict[str, str]:
    return {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
    }


def save_json(path: str | Path, payload: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def load_json(path: str | Path) -> Any:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)
