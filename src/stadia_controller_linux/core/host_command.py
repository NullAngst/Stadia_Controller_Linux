"""Runs tools from the host system (pkexec, udevadm, bluetoothctl, modinfo).

The environment is cleaned of the AppImage's Python and library paths so host
binaries load their own libraries, and LC_ALL=C keeps their output parseable.
"""

import os
import shutil
import subprocess
from dataclasses import dataclass

_STRIP = ("LD_LIBRARY_PATH", "LD_PRELOAD", "PYTHONHOME", "PYTHONPATH", "APPDIR", "APPIMAGE")


@dataclass(frozen=True)
class Result:
    code: int
    output: str

    @property
    def ok(self) -> bool:
        return self.code == 0


def host_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in _STRIP}
    env["LC_ALL"] = "C"
    return env


def available(tool: str) -> bool:
    return shutil.which(tool) is not None


def run(args: list[str], timeout: float = 30) -> Result:
    """Run args (no shell). Missing tool = code 127, timeout = code 124."""
    if not available(args[0]):
        return Result(127, f"{args[0]}: not found")
    try:
        done = subprocess.run(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            env=host_env(),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        return Result(124, out)
    return Result(done.returncode, done.stdout)
