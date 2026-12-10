import pytest

from stadia_controller_linux.core.errors import StepError
from stadia_controller_linux.core.serial_rules import Variant, variant_for


@pytest.mark.parametrize("serial", ["91000000", "92AB", "93", "9400ZZZZ"])
def test_blocked(serial):
    with pytest.raises(StepError):
        variant_for(serial)


@pytest.mark.parametrize(
    ("serial", "variant"),
    [
        ("9512", Variant.DVT),
        ("9700", Variant.DVT),
        ("9808ABC", Variant.DVT),
        ("9809ABC", Variant.PVT),
        ("9900", Variant.PVT),
        ("A1B2", Variant.PVT),
        ("", Variant.PVT),
    ],
)
def test_variants(serial, variant):
    assert variant_for(serial) is variant
