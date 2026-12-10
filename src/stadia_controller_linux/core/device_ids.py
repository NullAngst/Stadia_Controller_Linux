"""The USB identities a Stadia controller shows during a flash.

Read from Google's own flashing tool. The controller is 18d1:9400 in normal
mode (USB and Bluetooth), the NXP boot ROM after the unlock combo, and the
NXP flashloader once that has been loaded into RAM.
"""

from enum import Enum

GOOGLE_VID = 0x18D1
STADIA_PID = 0x9400
STADIA_OTHER_PID = 0x946B  # in Google's filter, purpose unknown; treated as wrong mode
NXP_ROM_VID = 0x1FC9
NXP_ROM_PID = 0x0135
FLASHLOADER_VID = 0x15A2
FLASHLOADER_PID = 0x0073


class Mode(Enum):
    NONE = "none"
    NORMAL = "normal"
    WRONG = "wrong_mode"
    SDP = "sdp"
    FLASHLOADER = "flashloader"


MODES = {
    (GOOGLE_VID, STADIA_PID): Mode.NORMAL,
    (GOOGLE_VID, STADIA_OTHER_PID): Mode.WRONG,
    (NXP_ROM_VID, NXP_ROM_PID): Mode.SDP,
    (FLASHLOADER_VID, FLASHLOADER_PID): Mode.FLASHLOADER,
}


def mode_for(vid: int, pid: int) -> Mode | None:
    return MODES.get((vid, pid))


def id_text(vid: int, pid: int) -> str:
    """18d1:9400 style text."""
    return f"{vid:04x}:{pid:04x}"


def spsdk_id(vid: int, pid: int) -> str:
    """0x18d1:0x9400 style text, the form SPSDK's scan() takes."""
    return f"0x{vid:04x}:0x{pid:04x}"
