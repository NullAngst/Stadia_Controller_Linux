"""The flash, in order. This is the only file that knows the sequence.

run_flash() is plain Python so tests can drive it with fakes; FlashJob runs
it on a QThread and turns its callbacks into signals.
"""

from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from ..core import (
    boot_slot,
    firmware_catalog,
    flash_config,
    flash_detect,
    flash_write,
    flashloader_session,
    image_info,
    mcu_detect,
    reconnect_check,
    sdp_stage,
)
from ..core.device_ids import Mode
from ..core.errors import StepError
from ..core.i18n import _
from ..core.serial_rules import Variant
from ..core.sleep_inhibit import SleepInhibitor

STEPS = ("load", "detect", "erase", "write", "restart", "confirm")

# What the controller's state is when a stage fails, and what to tell the user.
UNTOUCHED = "untouched"
NO_FLASHLOADER = "no_flashloader"
NOTHING_WRITTEN = "nothing_written"
PARTIAL_WRITE = "partial_write"
OLD_BUILD = "old_build"
NOT_SEEN = "not_seen"


def advice(stage: str, build: int | None = None) -> str:
    return {
        UNTOUCHED: _("Nothing was changed. Unplug and start over."),
        NO_FLASHLOADER: _("Nothing was changed. Unplug, then redo the unlock steps."),
        NOTHING_WRITTEN: _("Nothing was written to flash. Unplug, then redo the unlock steps."),
        PARTIAL_WRITE: _("The write stopped partway. Redo the unlock steps and flash again."),
        OLD_BUILD: _("The controller came back on build {build}. Run Check, then try again.").format(build=build),
        NOT_SEEN: _("Unplug, hold Stadia for 10 seconds, plug in, then press Check."),
    }[stage]


@dataclass(frozen=True)
class FlashPlan:
    folder: Path
    manifest: firmware_catalog.Manifest
    variant: Variant
    serial: str | None  # None when Check was skipped: no reconnect check
    start_mode: Mode  # SDP, or FLASHLOADER when a previous run got that far


@dataclass(frozen=True)
class FlashResult:
    confirmed: bool
    build: int | None


class FlashFailure(Exception):
    def __init__(self, stage: str, detail: str, build: int | None = None):
        super().__init__(detail)
        self.stage = stage
        self.detail = detail
        self.build = build


def run_flash(plan: FlashPlan, step, progress, log, *, load_flashloader=sdp_stage.load_flashloader,
              open_session=flashloader_session.wait_and_open, wait_for=reconnect_check.wait_for) -> FlashResult:
    """step(name, state) with state in running/done/failed; progress(0..1); log(line)."""
    stage = UNTOUCHED
    current = STEPS[0]
    try:
        image = firmware_catalog.load(plan.folder, firmware_catalog.IMAGE_FOR[plan.variant], plan.manifest)
        info = image_info.parse(image)
        if info.build != firmware_catalog.TARGET_BUILD:
            raise StepError(_("The firmware image is not one this tool can write.") + f" (build {info.build})")
        loader = firmware_catalog.load(plan.folder, firmware_catalog.FLASHLOADER, plan.manifest)
        fcb_vendor = firmware_catalog.load(plan.folder, firmware_catalog.FCB_VENDOR_ID, plan.manifest)
        fcb_winbond = firmware_catalog.load(plan.folder, firmware_catalog.FCB_WINBOND, plan.manifest)
        log(f"Image build {info.build}, {info.size} bytes, {info.partition.name} at 0x{info.partition.start:08X}")

        step(current, "running")
        if plan.start_mode is Mode.SDP:
            load_flashloader(loader, log)
        stage = NO_FLASHLOADER
        session = open_session(10, log)
        step(current, "done")
        try:
            current = "detect"
            stage = NOTHING_WRITTEN
            step(current, "running")
            log(f"MCU {mcu_detect.detect(session)}")
            chip = flash_detect.detect(session, fcb_vendor)
            log(f"Flash {chip.name}")
            flash_config.configure(session, chip, fcb_winbond)
            boot_slot.clear(session)
            step(current, "done")

            current = "erase"
            stage = PARTIAL_WRITE
            step(current, "running")
            flash_write.erase(session, info.partition.start, info.size, lambda f: progress(f * 0.5))
            step(current, "done")
            current = "write"
            step(current, "running")
            flash_write.write(session, info.partition.start, image, lambda f: progress(0.5 + f * 0.5))
            boot_slot.select(session, info.partition.slot)
            step(current, "done")

            current = "restart"
            step(current, "running")
            session.reset()
            step(current, "done")
        finally:
            session.close()

        current = "confirm"
        step(current, "running")
        if plan.serial is None:
            log("Check was skipped, so the build cannot be confirmed here")
            step(current, "done")
            return FlashResult(confirmed=False, build=None)
        back = wait_for(plan.serial)
        if not back.seen:
            raise FlashFailure(NOT_SEEN, _("The controller did not come back within 15 seconds."))
        log(f"Controller back on build {back.build}")
        if back.build != firmware_catalog.TARGET_BUILD:
            raise FlashFailure(OLD_BUILD, _("The build did not change."), back.build)
        step(current, "done")
        return FlashResult(confirmed=True, build=back.build)
    except FlashFailure:
        step(current, "failed")
        raise
    except StepError as exc:
        step(current, "failed")
        raise FlashFailure(stage, str(exc)) from exc
    except Exception as exc:  # anything unexpected still gets the right advice for the stage
        step(current, "failed")
        raise FlashFailure(stage, f"{exc.__class__.__name__}: {exc}") from exc


class FlashJob(QThread):
    step_changed = pyqtSignal(str, str)
    progress_changed = pyqtSignal(float)
    log_line = pyqtSignal(str)
    succeeded = pyqtSignal(object)  # FlashResult
    failed = pyqtSignal(str, str)  # advice, detail

    def __init__(self, plan: FlashPlan, parent=None):
        super().__init__(parent)
        self.plan = plan

    def run(self) -> None:
        with SleepInhibitor():
            try:
                result = run_flash(self.plan, self.step_changed.emit, self.progress_changed.emit, self.log_line.emit)
            except FlashFailure as failure:
                self.log_line.emit(f"FAILED ({failure.stage}): {failure.detail}")
                self.failed.emit(advice(failure.stage, failure.build), failure.detail)
                return
        self.succeeded.emit(result)
