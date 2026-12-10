"""Stand-ins for the controller, so the flash sequence runs without hardware."""

import hashlib
from pathlib import Path

from stadia_controller_linux.core import firmware_catalog
from stadia_controller_linux.core.errors import StepError
from stadia_controller_linux.core.flash_detect import FLEXSPI_RESULT, FlashChip
from stadia_controller_linux.core.mcu_detect import MCU_ID_REGISTER


def make_image(build: int = firmware_catalog.TARGET_BUILD, reset_handler: int = 0x60040501, size: int = 40000) -> bytes:
    """A minimal image with the same layout as Google's."""
    data = bytearray(size)
    data[4:8] = reset_handler.to_bytes(4, "little")
    base = 1024
    data[base : base + 4] = (0x747315A2).to_bytes(4, "little")
    data[base + 8 : base + 12] = (256).to_bytes(4, "little")
    data[base + 20 : base + 24] = build.to_bytes(4, "little")
    data[base + 252 : base + 256] = (0x4786CD88).to_bytes(4, "little")
    return bytes(data)


def firmware_folder(tmp: Path, image: bytes | None = None) -> firmware_catalog.Manifest:
    """Write fake firmware files to tmp and return a manifest whose hashes match them."""
    files = {
        "bruce_pvt_a_prod_signed.bin": image or make_image(),
        "bruce_dvt_a_stage_signed.bin": make_image(),
        "bruce_dvt_a_dev_signed.bin": make_image(),
        firmware_catalog.FLASHLOADER: b"flashloader" * 100,
        firmware_catalog.FCB_VENDOR_ID: b"V" * 512,
        firmware_catalog.FCB_WINBOND: b"W" * 512,
    }
    hashes = {}
    for name, data in files.items():
        (tmp / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    return firmware_catalog.Manifest(hashes, ())


class FakeSession:
    """Records every flashloader command in order."""

    def __init__(self, mcu=0x6C0000, chip=FlashChip.WINBOND_16M, fail_on=None):
        self.calls = []
        self.registers = {MCU_ID_REGISTER: mcu}
        self.chip = chip
        self.fail_on = fail_on
        self.result_reads = 0

    def _record(self, *call):
        self.calls.append(call)
        if self.fail_on and call[0] == self.fail_on:
            raise StepError(f"fake failure in {call[0]}")

    def read32(self, address):
        self._record("read32", address)
        if address == FLEXSPI_RESULT:
            self.result_reads += 1
            return 0 if self.result_reads < 3 else self.chip.value
        return self.registers.get(address, 0)

    def write32(self, address, value):
        self._record("write32", address, value)
        self.registers[address] = value

    def write(self, address, data, progress=None):
        self._record("write", address, len(data))
        if progress:
            progress(1.0)

    def erase(self, address, length):
        self._record("erase", address, length)

    def configure(self, address, mem_id):
        self._record("configure", address, mem_id)

    def reset(self):
        self._record("reset")

    def close(self):
        self.calls.append(("close",))
