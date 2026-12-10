"""The flash sequence matches Google's tool, and each failure lands on the right advice."""

import pytest
from fake_devices import FakeSession, firmware_folder, make_image

from stadia_controller_linux.core.device_ids import Mode
from stadia_controller_linux.core.flash_detect import FlashChip
from stadia_controller_linux.core.reconnect_check import Reconnect
from stadia_controller_linux.core.serial_rules import Variant
from stadia_controller_linux.jobs import flash_job
from stadia_controller_linux.jobs.flash_job import FlashFailure, FlashPlan, run_flash


def plan(tmp_path, serial="9900ABCD", start_mode=Mode.SDP, image=None):
    manifest = firmware_folder(tmp_path, image)
    return FlashPlan(tmp_path, manifest, Variant.PVT, serial, start_mode)


BACK_ON_TARGET = Reconnect(True, 337784)


def run(p, session, reconnect=BACK_ON_TARGET):
    loaded = []
    steps = []
    result = run_flash(
        p,
        lambda name, state: steps.append((name, state)),
        lambda fraction: None,
        lambda line: None,
        load_flashloader=lambda image, log: loaded.append(len(image)),
        open_session=lambda timeout, log: session,
        wait_for=lambda serial: reconnect,
    )
    return result, loaded, steps


def test_full_sequence_matches_google(tmp_path):
    session = FakeSession(chip=FlashChip.WINBOND_16M)
    result, loaded, steps = run(plan(tmp_path), session)
    assert result.confirmed and result.build == 337784
    assert loaded == [1100]
    calls = session.calls
    assert calls[0] == ("read32", 0x400D8260)
    assert calls[1] == ("write", 0x2000, 512)
    assert calls[2] == ("configure", 0x2000, 9)
    # read-modify-write of two FlexSPI registers, then five plain writes
    assert ("write32", 0x402A8080, 0x80000000) in calls
    assert ("write32", 0x402A80B0, 1) in calls
    # Winbond: its config block, then configure-memory
    i = calls.index(("write", 0x2000, 512), 3)
    assert calls[i + 1] == ("configure", 0x2000, 9)
    gpr = [c for c in calls if c[0] == "write32" and c[1] in (0x400F8030, 0x400F8034, 0x400F8038)]
    assert gpr == [("write32", 0x400F8030, 0), ("write32", 0x400F8034, 0), ("write32", 0x400F8038, 0), ("write32", 0x400F8038, 1)]
    erases = [c for c in calls if c[0] == "erase"]
    assert erases[0] == ("erase", 0x60040000, 16384)
    assert sum(c[2] for c in erases) == 40000
    assert ("write", 0x60040000, 40000) in calls
    assert calls[-2:] == [("reset",), ("close",)]
    assert [s for s in steps if s[1] == "done"] == [(name, "done") for name in flash_job.STEPS]


def test_giga_uses_config_word(tmp_path):
    session = FakeSession(chip=FlashChip.GIGA_16M)
    run(plan(tmp_path), session)
    assert ("write32", 0x2000, 0xC0000206) in session.calls


def test_flashloader_already_running_skips_sdp(tmp_path):
    _result, loaded, _steps = run(plan(tmp_path, start_mode=Mode.FLASHLOADER), FakeSession())
    assert loaded == []


def test_unknown_mcu_writes_nothing(tmp_path):
    session = FakeSession(mcu=0x123456)
    with pytest.raises(FlashFailure) as failure:
        run(plan(tmp_path), session)
    assert failure.value.stage == flash_job.NOTHING_WRITTEN
    assert not [c for c in session.calls if c[0] == "erase"]


def test_erase_failure_is_partial_write(tmp_path):
    with pytest.raises(FlashFailure) as failure:
        run(plan(tmp_path), FakeSession(fail_on="erase"))
    assert failure.value.stage == flash_job.PARTIAL_WRITE


def test_old_build_after_reset(tmp_path):
    with pytest.raises(FlashFailure) as failure:
        run(plan(tmp_path), FakeSession(), reconnect=Reconnect(True, 282115))
    assert failure.value.stage == flash_job.OLD_BUILD
    assert "282115" in flash_job.advice(failure.value.stage, failure.value.build)


def test_not_seen_after_reset(tmp_path):
    with pytest.raises(FlashFailure) as failure:
        run(plan(tmp_path), FakeSession(), reconnect=Reconnect(False))
    assert failure.value.stage == flash_job.NOT_SEEN


def test_skipped_check_is_unconfirmed(tmp_path):
    result, _loaded, _steps = run(plan(tmp_path, serial=None), FakeSession())
    assert not result.confirmed


def test_wrong_build_image_stops_before_anything(tmp_path):
    session = FakeSession()
    with pytest.raises(FlashFailure) as failure:
        run(plan(tmp_path, image=make_image(build=282115)), session)
    assert failure.value.stage == flash_job.UNTOUCHED
    assert session.calls == []
