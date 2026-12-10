"""Configures the flashloader's FlexSPI NOR driver for the detected chip."""

from .flash_detect import FCB_ADDRESS, FLEXSPI_MEM_ID, FlashChip

GIGA_CONFIG_WORD = 0xC0000206  # NXP FlexSPI NOR config option word; the flashloader probes the chip for the rest


def configure(session, chip: FlashChip, fcb_winbond: bytes) -> None:
    if chip is FlashChip.GIGA_16M:
        session.write32(FCB_ADDRESS, GIGA_CONFIG_WORD)
    else:
        session.write(FCB_ADDRESS, fcb_winbond)
    session.configure(FCB_ADDRESS, FLEXSPI_MEM_ID)
