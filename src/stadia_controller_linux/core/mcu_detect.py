"""Reads the MCU silicon ID and stops on anything Google's tool did not know."""

from .errors import StepError
from .i18n import _

MCU_ID_REGISTER = 0x400D8260
KNOWN_MCUS = {0x6C0000: "106XA0", 0x6C0001: "106XA1"}


def detect(session) -> str:
    value = session.read32(MCU_ID_REGISTER)
    name = KNOWN_MCUS.get(value)
    if name is None:
        raise StepError(
            _("This controller is not one this tool knows (MCU 0x{value:08X}). Nothing was written.").format(value=value)
        )
    return name
