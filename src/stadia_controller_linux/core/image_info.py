"""Parses a Stadia firmware image: build number, target partition, boot slot.

Layout read from Google's tool and checked against every mirrored image:
build info at offset 1024 (header, size 256, build at +20, footer at +252),
reset handler at offset 4. The reset handler's address picks the partition.
"""

import struct
from dataclasses import dataclass

from .errors import StepError
from .i18n import _

IVT_MAGIC = bytes([0xD1, 0x00, 0x20, 0x41])
BUILD_INFO_OFFSET = 1024
BUILD_INFO_SIZE = 256
BUILD_INFO_HEADER = 0x747315A2
BUILD_INFO_FOOTER = 0x4786CD88
RESET_HANDLER_OFFSET = 4


@dataclass(frozen=True)
class Partition:
    name: str
    start: int
    size: int
    slot: int | None  # value for the boot slot register; None = never written


PARTITIONS = (
    Partition("App A", 0x60040000, 0x7C0000, 1),
    Partition("Bootloader A", 0x60800000, 0x20000, None),
    Partition("Bootloader B", 0x60820000, 0x20000, None),
    Partition("App B", 0x60840000, 0x7C0000, 2),
)


@dataclass(frozen=True)
class ImageInfo:
    build: int
    partition: Partition
    size: int


def _refuse(detail: str) -> StepError:
    """One translated sentence; the English detail is for the log and bug reports."""
    return StepError(_("The firmware image is not one this tool can write.") + f" ({detail})")


def partition_for(address: int) -> Partition:
    for part in PARTITIONS:
        if part.start <= address < part.start + part.size:
            return part
    raise _refuse(f"reset handler 0x{address:08X} is outside every partition")


def parse(data: bytes) -> ImageInfo:
    if len(data) < BUILD_INFO_OFFSET + BUILD_INFO_SIZE:
        raise _refuse("too short")
    if data[:4] == IVT_MAGIC:
        raise _refuse("bootable image with an IVT; no known Stadia image is, so this path is not implemented")
    header, _version, size = struct.unpack_from("<III", data, BUILD_INFO_OFFSET)
    build = struct.unpack_from("<I", data, BUILD_INFO_OFFSET + 20)[0]
    footer = struct.unpack_from("<I", data, BUILD_INFO_OFFSET + 252)[0]
    if header != BUILD_INFO_HEADER or footer != BUILD_INFO_FOOTER or size != BUILD_INFO_SIZE:
        raise _refuse("no valid build info block")
    reset_handler = struct.unpack_from("<I", data, RESET_HANDLER_OFFSET)[0]
    part = partition_for(reset_handler)
    if part.slot is None:
        raise _refuse(f"targets {part.name}, which this tool never writes")
    if len(data) > part.size:
        raise _refuse(f"{len(data)} bytes is larger than {part.name}")
    return ImageInfo(build=build, partition=part, size=len(data))
