"""Decides from the serial number which firmware image a controller gets.

Same rules as Google's tool: four prefixes are refused, early hardware (DVT)
gets the DVT image, everything else is retail (PVT).
"""

from enum import Enum

from .errors import StepError
from .i18n import _

BLOCKED_PREFIXES = ("91", "92", "93", "94")
DVT_PREFIXES = ("95", "96", "97")
DVT_98_BELOW = "9809"  # serials starting 98 and sorting below this are DVT


class Variant(Enum):
    PVT = "pvt"
    DVT = "dvt"


def variant_for(serial: str) -> Variant:
    prefix = serial[:2]
    if prefix in BLOCKED_PREFIXES:
        raise StepError(
            _("Controllers with a serial starting {prefix} cannot be flashed. Google's tool refused them too.").format(
                prefix=prefix
            )
        )
    if prefix in DVT_PREFIXES:
        return Variant.DVT
    if prefix == "98" and serial[:4] < DVT_98_BELOW:
        return Variant.DVT
    return Variant.PVT
