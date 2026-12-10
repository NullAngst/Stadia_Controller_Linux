import hashlib
import io

from stadia_controller_linux.core.firmware_catalog import Manifest, Mirror
from stadia_controller_linux.core.firmware_download import Outcome, download_missing, download_one

GOOD = b"the real file"
MIRRORS = (
    Mirror("one", "https://raw.githubusercontent.com/one/{name}"),
    Mirror("two", "https://raw.githubusercontent.com/two/{name}"),
    Mirror("three", "https://raw.githubusercontent.com/three/{name}"),
)


def manifest():
    return Manifest({"f.bin": hashlib.sha256(GOOD).hexdigest()}, MIRRORS)


def opener_for(served: dict):
    def opener(url, timeout):
        if url not in served:
            raise OSError("404")
        return io.BytesIO(served[url])

    return opener


def test_falls_through_to_a_good_mirror(tmp_path):
    served = {
        "https://raw.githubusercontent.com/two/f.bin": b"wrong file",
        "https://raw.githubusercontent.com/three/f.bin": GOOD,
    }
    assert download_one(tmp_path, "f.bin", manifest(), opener_for(served)) is Outcome.SAVED
    assert (tmp_path / "f.bin").read_bytes() == GOOD
    assert download_one(tmp_path, "f.bin", manifest(), opener_for({})) is Outcome.ALREADY_OK


def test_bad_hash_everywhere_saves_nothing(tmp_path):
    served = {m.template.format(name="f.bin"): b"wrong" for m in MIRRORS}
    assert download_one(tmp_path, "f.bin", manifest(), opener_for(served)) is Outcome.BAD_HASH
    assert not (tmp_path / "f.bin").exists()


def test_unreachable(tmp_path):
    results = download_missing(tmp_path, manifest(), opener=opener_for({}))
    assert results == {"f.bin": Outcome.UNREACHABLE}


def test_other_hosts_are_never_contacted(tmp_path):
    contacted = []

    def opener(url, timeout):
        contacted.append(url)
        return io.BytesIO(GOOD)

    evil = Manifest(manifest().hashes, (Mirror("evil", "http://example.com/{name}"),))
    assert download_one(tmp_path, "f.bin", evil, opener) is Outcome.UNREACHABLE
    assert contacted == []
