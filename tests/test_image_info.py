import pytest
from fake_devices import make_image

from stadia_controller_linux.core import image_info
from stadia_controller_linux.core.errors import StepError


def test_app_a_image():
    info = image_info.parse(make_image())
    assert info.build == 337784
    assert info.partition.name == "App A"
    assert info.partition.start == 0x60040000
    assert info.partition.slot == 1


def test_app_b_image():
    assert image_info.parse(make_image(reset_handler=0x60840401)).partition.slot == 2


def test_bootloader_target_refused():
    with pytest.raises(StepError):
        image_info.parse(make_image(reset_handler=0x60800101))


def test_ivt_bootable_refused():
    data = bytearray(make_image())
    data[:4] = image_info.IVT_MAGIC
    with pytest.raises(StepError):
        image_info.parse(bytes(data))


def test_bad_header_refused():
    data = bytearray(make_image())
    data[1024] ^= 0xFF
    with pytest.raises(StepError):
        image_info.parse(bytes(data))


def test_short_file_refused():
    with pytest.raises(StepError):
        image_info.parse(b"\0" * 100)
