"""The SRC general-purpose registers that tell Google's bootloader which app to boot."""

SRC_GPR = (0x400F8030, 0x400F8034, 0x400F8038)
SLOT_REGISTER = 0x400F8038


def clear(session) -> None:
    for address in SRC_GPR:
        session.write32(address, 0)


def select(session, slot: int) -> None:
    """slot 1 = App A, 2 = App B (from image_info.Partition.slot)."""
    session.write32(SLOT_REGISTER, slot)
