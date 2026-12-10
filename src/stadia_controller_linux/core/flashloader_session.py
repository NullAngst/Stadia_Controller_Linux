"""An open connection to the NXP flashloader (15a2:0073), through SPSDK's McuBoot.

Every method raises StepError on failure, with SPSDK's status text attached,
so callers never check return values.
"""

import time

from .device_ids import FLASHLOADER_PID, FLASHLOADER_VID, spsdk_id
from .errors import StepError
from .i18n import _

TIMEOUT_MS = 10000


class Session:
    def __init__(self, mcuboot):
        self.mb = mcuboot

    def _check(self, ok: bool, what: str) -> None:
        if not ok:
            raise StepError(
                _("The flashloader refused {what}: {status}").format(what=what, status=self.mb.status_string)
            )

    def _call(self, what: str, fn, *args, **kwargs):
        from spsdk.exceptions import SPSDKError

        try:
            return fn(*args, **kwargs)
        except SPSDKError as exc:
            raise StepError(_("The flashloader stopped answering during {what}: {error}").format(what=what, error=exc)) from exc

    def read32(self, address: int) -> int:
        data = self._call("read-memory", self.mb.read_memory, address, 4)
        if not data or len(data) != 4:
            raise StepError(_("The flashloader returned no data for 0x{address:08X}.").format(address=address))
        return int.from_bytes(data, "little")

    def write32(self, address: int, value: int) -> None:
        self._check(self._call("fill-memory", self.mb.fill_memory, address, 4, value), "fill-memory")

    def write(self, address: int, data: bytes, progress=None) -> None:
        callback = (lambda done, total: progress(done / total)) if progress else None
        ok = self._call("write-memory", self.mb.write_memory, address, data, 0, callback)
        self._check(ok, "write-memory")

    def erase(self, address: int, length: int) -> None:
        self._check(self._call("flash-erase-region", self.mb.flash_erase_region, address, length, 0), "flash-erase-region")

    def configure(self, address: int, mem_id: int) -> None:
        self._check(self._call("configure-memory", self.mb.configure_memory, address, mem_id), "configure-memory")

    def reset(self) -> None:
        from spsdk.exceptions import SPSDKError

        try:
            self.mb.reset(reopen=False)
        except SPSDKError:
            pass  # the device resets and vanishes, which is the point

    def close(self) -> None:
        try:
            self.mb.close()
        except Exception:
            pass


def wait_and_open(timeout_s: float = 10, log=lambda _line: None) -> Session:
    """Wait for the flashloader to enumerate, then open it."""
    from spsdk.exceptions import SPSDKError
    from spsdk.mboot.interfaces.usb import MbootUSBInterface
    from spsdk.mboot.mcuboot import McuBoot

    deadline = time.monotonic() + timeout_s
    device_id = spsdk_id(FLASHLOADER_VID, FLASHLOADER_PID)
    last_error = None
    while time.monotonic() < deadline:
        interfaces = MbootUSBInterface.scan(device_id=device_id, timeout=TIMEOUT_MS)
        if interfaces:
            mb = McuBoot(interfaces[0], cmd_exception=False)
            try:
                mb.open()
                log("Flashloader open")
                return Session(mb)
            except SPSDKError as exc:  # still enumerating, or no permission yet
                last_error = exc
        time.sleep(0.25)
    if last_error:
        raise StepError(_("The flashloader appeared but could not be opened: {error}").format(error=last_error))
    raise StepError(_("The flashloader did not appear. Unplug, then do the unlock steps again."))
