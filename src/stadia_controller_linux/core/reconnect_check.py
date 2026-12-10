"""After the reset, waits for the same controller to come back and reads its build."""

import time
from dataclasses import dataclass

from . import controller_info, usb_scan
from .errors import StepError

WAIT_S = 15


@dataclass(frozen=True)
class Reconnect:
    seen: bool
    build: int | None = None


def wait_for(serial: str, timeout_s: float = WAIT_S, find=usb_scan.find_normal, read_build=controller_info.read_build,
             sleep=time.sleep) -> Reconnect:
    waited = 0.0
    while waited < timeout_s:
        dev = find(serial)
        if dev is not None:
            try:
                return Reconnect(seen=True, build=read_build(dev))
            except StepError:
                pass  # still booting; try again
        sleep(0.25)
        waited += 0.25
    return Reconnect(seen=False)
