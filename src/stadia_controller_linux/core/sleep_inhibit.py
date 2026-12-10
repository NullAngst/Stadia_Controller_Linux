"""Blocks system sleep while firmware is being written, using systemd-inhibit.

Skipped quietly where systemd-inhibit does not exist.
"""

import subprocess

from . import host_command


class SleepInhibitor:
    def __init__(self):
        self._proc = None

    def __enter__(self):
        if host_command.available("systemd-inhibit"):
            try:
                self._proc = subprocess.Popen(
                    [
                        "systemd-inhibit",
                        "--what=sleep:idle",
                        "--who=Stadia Controller Linux",
                        "--why=Writing controller firmware",
                        "--mode=block",
                        "sleep",
                        "86400",
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=host_command.host_env(),
                )
            except OSError:
                self._proc = None
        return self

    def __exit__(self, *exc_info):
        if self._proc:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        return False
