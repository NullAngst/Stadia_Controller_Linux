"""Downloads missing firmware files from the mirrors and keeps only verified copies.

This is the app's only network access. It runs when the user presses
Download, talks HTTPS to raw.githubusercontent.com only, and tries the
mirrors in the order firmware.sha256 lists them.
"""

import os
import tempfile
import urllib.request
from enum import Enum
from pathlib import Path
from urllib.parse import urlparse

from .firmware_catalog import FileState, Manifest, file_state, sha256

ALLOWED_HOST = "raw.githubusercontent.com"
MAX_BYTES = 8 * 1024 * 1024  # the largest file is about 1 MB
TIMEOUT_S = 30


class Outcome(Enum):
    ALREADY_OK = "already_ok"
    SAVED = "saved"
    BAD_HASH = "bad_hash"  # every mirror that answered served a wrong file
    UNREACHABLE = "unreachable"


def _fetch(url: str, opener) -> bytes | None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        return None
    try:
        with opener(url, timeout=TIMEOUT_S) as response:
            data = response.read(MAX_BYTES + 1)
    except OSError:
        return None
    return data if len(data) <= MAX_BYTES else None


def _save(folder: Path, name: str, data: bytes) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=f".{name}.")
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
    os.replace(tmp, folder / name)


def download_one(folder: Path, name: str, manifest: Manifest, opener=urllib.request.urlopen) -> Outcome:
    if file_state(folder, name, manifest) is FileState.OK:
        return Outcome.ALREADY_OK
    answered = False
    for mirror in manifest.mirrors:
        data = _fetch(mirror.template.format(name=name), opener)
        if data is None:
            continue
        answered = True
        if sha256(data) == manifest.hashes[name]:
            _save(folder, name, data)
            return Outcome.SAVED
    return Outcome.BAD_HASH if answered else Outcome.UNREACHABLE


def download_missing(folder: Path, manifest: Manifest, report=None, opener=urllib.request.urlopen) -> dict[str, Outcome]:
    """Fetch every file that is missing or bad. report(name, outcome) after each."""
    results = {}
    for name in manifest.hashes:
        outcome = download_one(folder, name, manifest, opener)
        results[name] = outcome
        if report:
            report(name, outcome)
    return results
