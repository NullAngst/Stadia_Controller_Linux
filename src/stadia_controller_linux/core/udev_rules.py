"""Writes, removes and explains the udev rule that lets a normal user reach the controller.

One file, installed with pkexec. When pkexec is missing or no polkit agent
answers, the caller shows manual_commands() for the user to run with sudo.
"""

import os
import shlex
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import host_command

RULES_PATH = "/etc/udev/rules.d/70-stadia-controller-linux.rules"
SEATS_DIR = "/run/systemd/seats"  # present under systemd-logind and elogind

RULE_LINES = (
    "# Stadia controller, normal mode: USB info interface",
    'SUBSYSTEM=="usb", ATTRS{idVendor}=="18d1", ATTRS{idProduct}=="9400"',
    "# Stadia controller hidraw, USB or Bluetooth",
    'KERNEL=="hidraw*", KERNELS=="*18D1:9400*"',
    "# NXP boot ROM (Serial Download Protocol)",
    'KERNEL=="hidraw*", ATTRS{idVendor}=="1fc9", ATTRS{idProduct}=="0135"',
    'SUBSYSTEM=="usb", ATTRS{idVendor}=="1fc9", ATTRS{idProduct}=="0135"',
    "# NXP MCU flashloader",
    'KERNEL=="hidraw*", ATTRS{idVendor}=="15a2", ATTRS{idProduct}=="0073"',
    'SUBSYSTEM=="usb", ATTRS{idVendor}=="15a2", ATTRS{idProduct}=="0073"',
)

INSTALL_SCRIPT = (
    'install -m 0644 "$1" "$2" && udevadm control --reload-rules'
    " && udevadm trigger --subsystem-match=usb --subsystem-match=hidraw"
)
REMOVE_SCRIPT = 'rm -f "$1" && udevadm control --reload-rules'


@dataclass(frozen=True)
class Outcome:
    done: bool
    needs_manual: bool  # pkexec missing or no polkit agent: show manual_commands()
    output: str


def logind_running() -> bool:
    return os.path.isdir(SEATS_DIR)


def rules_text(uaccess: bool | None = None) -> str:
    """The rule file. Without logind, uaccess does nothing, so MODE 0666 stands in."""
    if uaccess is None:
        uaccess = logind_running()
    grant = 'TAG+="uaccess"' if uaccess else 'TAG+="uaccess", MODE="0666"'
    lines = ["# Installed by Stadia Controller Linux. Safe to delete."]
    for text in RULE_LINES:
        lines.append(text if text.startswith("#") else f"{text}, {grant}")
    return "\n".join(lines) + "\n"


def installed() -> bool:
    return Path(RULES_PATH).is_file()


def up_to_date() -> bool:
    try:
        return Path(RULES_PATH).read_text(encoding="utf-8") == rules_text()
    except OSError:
        return False


def _pkexec(script: str, *args: str) -> Outcome:
    if not host_command.available("pkexec"):
        return Outcome(False, True, "pkexec: not found")
    result = host_command.run(["pkexec", "sh", "-c", script, "sh", *args], timeout=300)
    # 126: the user dismissed the dialog. 127: not authorized or no polkit agent.
    return Outcome(result.ok, result.code == 127, result.output)


def install() -> Outcome:
    fd, tmp = tempfile.mkstemp(prefix="stadia_controller_linux.", suffix=".rules")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(rules_text())
        os.chmod(tmp, 0o644)
        return _pkexec(INSTALL_SCRIPT, tmp, RULES_PATH)
    finally:
        os.unlink(tmp)


def remove() -> Outcome:
    return _pkexec(REMOVE_SCRIPT, RULES_PATH)


def manual_commands() -> str:
    """Terminal commands that do what install() does, for copy and paste."""
    return (
        f"sudo tee {shlex.quote(RULES_PATH)} > /dev/null << 'EOF'\n"
        f"{rules_text()}"
        "EOF\n"
        "sudo udevadm control --reload-rules\n"
        "sudo udevadm trigger --subsystem-match=usb --subsystem-match=hidraw\n"
    )
