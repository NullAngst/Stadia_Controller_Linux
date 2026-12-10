"""Loads Google's flashloader into the controller's RAM through the NXP boot ROM.

SPSDK does the Serial Download Protocol. Two writes, same as Google's tool:
WRITE_FILE to OCRAM, then JUMP_ADDRESS to the image's boot header. The
device drops off USB after the jump and comes back as the flashloader.
"""

from .device_ids import NXP_ROM_PID, NXP_ROM_VID, spsdk_id
from .errors import StepError
from .i18n import _

OCRAM_LOAD_ADDRESS = 0x20000000
JUMP_ADDRESS = 0x20000400  # the flashloader's IVT, 1 KiB into the image
TIMEOUT_MS = 5000


def load_flashloader(image: bytes, log) -> None:
    """Send the flashloader and start it. log(str) gets one line per step."""
    from spsdk.exceptions import SPSDKError
    from spsdk.sdp.interfaces.usb import SdpUSBInterface
    from spsdk.sdp.sdp import SDP

    interfaces = SdpUSBInterface.scan(device_id=spsdk_id(NXP_ROM_VID, NXP_ROM_PID), timeout=TIMEOUT_MS)
    if not interfaces:
        raise StepError(_("The unlocked controller is not there anymore. Unplug and do the unlock steps again."))
    sdp = SDP(interfaces[0], cmd_exception=False)
    try:
        sdp.open()
    except SPSDKError as exc:
        raise StepError(_("Could not open the unlocked controller: {error}").format(error=exc)) from exc
    try:
        log(f"SDP write_file 0x{OCRAM_LOAD_ADDRESS:08X}, {len(image)} bytes")
        try:
            written = sdp.write_file(OCRAM_LOAD_ADDRESS, image)
        except SPSDKError as exc:
            raise StepError(_("Sending the flashloader failed: {error}").format(error=exc)) from exc
        # Google's tool logged this status and carried on; a bad load simply
        # means no flashloader appears, which the next step catches.
        hab = sdp.hab_status or 0
        log(f"SDP write_file status: {'ok' if written else 'not ok'}, HAB 0x{hab:08X}")
        log(f"SDP jump 0x{JUMP_ADDRESS:08X}")
        try:
            sdp.jump_and_run(JUMP_ADDRESS)
        except SPSDKError as exc:
            log(f"SDP jump ended with {exc.__class__.__name__}; expected when the device re-enumerates")
    finally:
        try:
            sdp.close()
        except Exception:  # the device is usually gone by now
            pass
