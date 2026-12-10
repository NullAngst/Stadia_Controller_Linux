"""Finds out which 16 MB SPI flash chip the controller has.

Loads Google's vendor-ID flash config block, sets the FlexSPI registers the
way Google's tool did, then polls the result register for the chip ID.
"""

import time
from enum import Enum

from .errors import StepError
from .i18n import _

FCB_ADDRESS = 0x2000  # RAM where a flash config block is staged
FLEXSPI_MEM_ID = 9  # FlexSPI NOR in the MCU bootloader protocol
FLEXSPI_BASE = 0x402A8000
FLEXSPI_RESULT = 0x402A8100

# (offset from FLEXSPI_BASE, value, OR into the current value instead of writing)
REGISTER_SEQUENCE = (
    (0x80, 0x80000000, True),
    (0x14, 0x1E, True),
    (0xA0, 0x0, False),
    (0xB8, 0x1, False),
    (0xBC, 0x1, False),
    (0xA4, 0x2, False),
    (0xB0, 0x1, False),
)


class FlashChip(Enum):
    GIGA_16M = 0x17C8
    WINBOND_16M = 0x17EF


def _apply(session, offset: int, value: int, merge: bool) -> None:
    address = FLEXSPI_BASE + offset
    if merge:
        current = session.read32(address)
        value = (current | value) & 0xFFFFFFFF
        if value == current:
            return
    session.write32(address, value)


def detect(session, fcb_vendor_id: bytes, timeout_s: float = 5, sleep=time.sleep) -> FlashChip:
    session.write(FCB_ADDRESS, fcb_vendor_id)
    session.configure(FCB_ADDRESS, FLEXSPI_MEM_ID)
    for offset, value, merge in REGISTER_SEQUENCE:
        _apply(session, offset, value, merge)
    waited = 0.0
    result = session.read32(FLEXSPI_RESULT)
    while result == 0 and waited < timeout_s:
        sleep(0.05)
        waited += 0.05
        result = session.read32(FLEXSPI_RESULT)
    try:
        return FlashChip(result)
    except ValueError:
        raise StepError(
            _("This controller is not one this tool knows (flash 0x{value:04X}). Nothing was written.").format(value=result)
        ) from None
