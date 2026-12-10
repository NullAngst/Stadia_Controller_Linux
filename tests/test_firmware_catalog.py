import pytest
from fake_devices import firmware_folder

from stadia_controller_linux.core import firmware_catalog
from stadia_controller_linux.core.errors import StepError
from stadia_controller_linux.core.firmware_catalog import FileState


def test_manifest_lists_six_files_and_three_mirrors():
    manifest = firmware_catalog.load_manifest()
    assert len(manifest.hashes) == 6
    assert all(len(h) == 64 for h in manifest.hashes.values())
    assert {m.name for m in manifest.mirrors} == {"ChristopherKlay", "hazrpg", "uchks"}
    assert all(m.template.startswith("https://raw.githubusercontent.com/") and "{name}" in m.template for m in manifest.mirrors)
    for name in (*firmware_catalog.IMAGE_FOR.values(), firmware_catalog.FLASHLOADER, firmware_catalog.FCB_VENDOR_ID, firmware_catalog.FCB_WINBOND):
        assert name in manifest.hashes


def test_states_and_load(tmp_path):
    manifest = firmware_folder(tmp_path)
    assert firmware_catalog.all_ok(tmp_path, manifest)
    (tmp_path / firmware_catalog.FCB_WINBOND).write_bytes(b"tampered")
    assert firmware_catalog.file_state(tmp_path, firmware_catalog.FCB_WINBOND, manifest) is FileState.BAD
    with pytest.raises(StepError):
        firmware_catalog.load(tmp_path, firmware_catalog.FCB_WINBOND, manifest)
    (tmp_path / firmware_catalog.FLASHLOADER).unlink()
    assert firmware_catalog.file_state(tmp_path, firmware_catalog.FLASHLOADER, manifest) is FileState.MISSING
    assert not firmware_catalog.all_ok(tmp_path, manifest)
