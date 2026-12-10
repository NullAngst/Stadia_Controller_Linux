"""Keeps one log file per app run, so a failed flash can be reported in full.

Files go to $XDG_STATE_HOME/stadia_controller_linux/ (~/.local/state/...).
"""

import os
import time
from pathlib import Path


def log_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "stadia_controller_linux"


class SessionLog:
    def __init__(self, folder: Path | None = None):
        self.lines: list[str] = []
        self.path: Path | None = None
        folder = folder or log_dir()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            self.path = folder / time.strftime("run_%Y%m%d_%H%M%S.log")
            self._handle = self.path.open("a", encoding="utf-8")
        except OSError:
            self.path = None
            self._handle = None

    def write(self, line: str) -> str:
        stamped = f"{time.strftime('%H:%M:%S')}  {line}"
        self.lines.append(stamped)
        if self._handle:
            self._handle.write(stamped + "\n")
            self._handle.flush()
        return stamped

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"
