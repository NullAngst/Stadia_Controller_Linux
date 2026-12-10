"""Knows which firmware files exist, where they live, and whether they are intact.

firmware/firmware.sha256 is the single list of file names, hashes and mirrors.
Files live in the download folder, or in a folder the user picks in Settings.
"""

import hashlib
import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .errors import StepError
from .i18n import _
from .serial_rules import Variant

TARGET_BUILD = 337784
MANIFEST_PATH = Path(__file__).resolve().parent.parent / "firmware" / "firmware.sha256"

IMAGE_FOR = {
    Variant.PVT: "bruce_pvt_a_prod_signed.bin",
    Variant.DVT: "bruce_dvt_a_stage_signed.bin",
}
FLASHLOADER = "restricted_ivt_flashloader.bin"
FCB_VENDOR_ID = "flashloader_fcb_get_vendor_id.bin"
FCB_WINBOND = "flashloader_fcb_w25q128jw.bin"


class FileState(Enum):
    OK = "ok"
    MISSING = "missing"
    BAD = "bad"


@dataclass(frozen=True)
class Mirror:
    name: str
    template: str  # URL with {name} where the file name goes


@dataclass(frozen=True)
class Manifest:
    hashes: dict[str, str]
    mirrors: tuple[Mirror, ...]


def load_manifest(path: Path = MANIFEST_PATH) -> Manifest:
    hashes: dict[str, str] = {}
    mirrors: list[Mirror] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("# mirror "):
            name, template = line.split(maxsplit=3)[2:]
            mirrors.append(Mirror(name, template))
        elif line and not line.startswith("#"):
            digest, name = line.split(maxsplit=1)
            hashes[name.lstrip("*")] = digest.lower()
    return Manifest(hashes, tuple(mirrors))


def default_folder() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "stadia_controller_linux" / "firmware"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_state(folder: Path, name: str, manifest: Manifest) -> FileState:
    path = folder / name
    if not path.is_file():
        return FileState.MISSING
    return FileState.OK if sha256(path.read_bytes()) == manifest.hashes[name] else FileState.BAD


def states(folder: Path, manifest: Manifest) -> dict[str, FileState]:
    return {name: file_state(folder, name, manifest) for name in manifest.hashes}


def all_ok(folder: Path, manifest: Manifest) -> bool:
    return all(state is FileState.OK for state in states(folder, manifest).values())


def load(folder: Path, name: str, manifest: Manifest) -> bytes:
    """The bytes of one file, only if its hash matches."""
    path = folder / name
    if not path.is_file():
        raise StepError(_("Firmware file {name} is missing. Download it on the Setup page.").format(name=name))
    data = path.read_bytes()
    if sha256(data) != manifest.hashes[name]:
        raise StepError(_("Firmware file {name} does not match its known hash. Download it again.").format(name=name))
    return data
