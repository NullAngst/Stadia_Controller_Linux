"""Checks the plugged-in controller: mode, serial, build, battery, image variant."""

from dataclasses import dataclass

from PyQt6.QtCore import QThread, pyqtSignal

from ..core import controller_info, usb_scan
from ..core.device_ids import Mode, id_text
from ..core.errors import StepError
from ..core.firmware_catalog import TARGET_BUILD
from ..core.i18n import _
from ..core.serial_rules import Variant, variant_for


@dataclass(frozen=True)
class CheckResult:
    mode: Mode
    message: str
    ready: bool  # True = gates pass, go on to Unlock
    info: controller_info.ControllerInfo | None = None
    variant: Variant | None = None


def run_check() -> CheckResult:
    try:
        found = usb_scan.current()
    except StepError as exc:
        return CheckResult(Mode.NONE, str(exc), False)
    if found is None:
        return CheckResult(Mode.NONE, _("No controller found. Plug it in with a USB data cable."), False)
    if found.mode is Mode.WRONG:
        return CheckResult(found.mode, _("The controller is in a mode this tool does not use ({device}). Unplug it and plug it in normally.").format(device=id_text(found.vid, found.pid)), False)
    if found.mode in (Mode.SDP, Mode.FLASHLOADER):
        return CheckResult(found.mode, _("The controller is already unlocked. Unplug it and plug it in normally to check it."), False)

    dev = usb_scan.find_normal()
    if dev is None:
        return CheckResult(Mode.NONE, _("The controller went away. Plug it in again."), False)
    try:
        info = controller_info.read_info(dev)
        variant = variant_for(info.serial)
    except StepError as exc:
        return CheckResult(found.mode, str(exc), False)
    if info.bluetooth and info.build >= TARGET_BUILD:
        message = _("Already in Bluetooth mode, build {build}. Go to Pair.").format(build=info.build)
        return CheckResult(found.mode, message, False, info, variant)
    if info.battery < controller_info.MIN_BATTERY:
        message = _("Battery is at {percent}%. Charge it to at least 10% first; from empty that takes up to 30 minutes.").format(percent=info.battery)
        return CheckResult(found.mode, message, False, info, variant)
    return CheckResult(found.mode, _("Ready. Go on to unlock the controller."), True, info, variant)


class CheckJob(QThread):
    finished_check = pyqtSignal(object)  # CheckResult

    def run(self) -> None:
        self.finished_check.emit(run_check())
