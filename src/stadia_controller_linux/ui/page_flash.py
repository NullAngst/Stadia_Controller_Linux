"""Flash: checks the gates, runs FlashJob, shows each step, the progress and the log."""

from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel, QPlainTextEdit, QProgressBar, QVBoxLayout

from ..core import usb_scan
from ..core.device_ids import Mode
from ..core.errors import StepError
from ..core.i18n import _
from ..core.serial_rules import Variant
from ..jobs.flash_job import FlashJob, FlashPlan
from .page_base import Page
from .status_dot import StatusDot

DOT_FOR = {"running": "running", "done": "ok", "failed": "bad"}


def step_names() -> dict[str, str]:
    return {
        "load": _("Load flashloader"),
        "detect": _("Detect chip"),
        "erase": _("Erase"),
        "write": _("Write"),
        "restart": _("Restart"),
        "confirm": _("Confirm"),
    }


class PageFlash(Page):
    def __init__(self, state, nav):
        super().__init__(_("Write Bluetooth firmware"), state, nav)
        self.job = None
        self.text(_("DO NOT UNPLUG THE CONTROLLER UNTIL THIS FINISHES."), "Warning")
        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(16, 12, 16, 12)
        self.dots = {}
        for row, (key, name) in enumerate(step_names().items()):
            dot = StatusDot()
            self.dots[key] = dot
            grid.addWidget(dot, row, 0)
            grid.addWidget(QLabel(name), row, 1)
        grid.setColumnStretch(1, 1)
        self.body.addWidget(card)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.body.addWidget(self.bar)

        self.failure = QFrame()
        self.failure.setObjectName("Card")
        fail_layout = QVBoxLayout(self.failure)
        self.failure_advice = QLabel()
        self.failure_advice.setObjectName("Warning")
        self.failure_advice.setWordWrap(True)
        self.failure_detail = QLabel()
        self.failure_detail.setObjectName("Muted")
        self.failure_detail.setWordWrap(True)
        fail_layout.addWidget(self.failure_advice)
        fail_layout.addWidget(self.failure_detail)
        self.failure.hide()
        self.body.addWidget(self.failure)

        self.gate = self.text("", "Warning")
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(150)
        self.body.addWidget(self.log)
        self.start_btn = self.button(_("Start"), self.start, primary=True)

    def gate_message(self) -> str:
        if not self.state.firmware_ok():
            return _("Firmware files are missing. Download them on the Setup page.")
        check = self.state.check
        if not self.state.settings.skip_check() and not (check and check.ready):
            return _("Run Check first. (Settings can skip it, at your own risk.)")
        try:
            found = usb_scan.current()
        except StepError as exc:
            return str(exc)
        if not found or found.mode not in (Mode.SDP, Mode.FLASHLOADER):
            return _("The controller is not unlocked yet. Follow the Unlock steps.")
        return ""

    def entered(self) -> None:
        if self.job is None:
            self.gate.setText(self.gate_message())

    def start(self) -> None:
        message = self.gate_message()
        self.gate.setText(message)
        if message:
            return
        check = self.state.check
        skipped = self.state.settings.skip_check() and not (check and check.ready)
        plan = FlashPlan(
            folder=self.state.firmware_folder(),
            manifest=self.state.manifest,
            variant=Variant.PVT if skipped else check.variant,
            serial=None if skipped else check.info.serial,
            start_mode=usb_scan.current().mode,
        )
        for dot in self.dots.values():
            dot.set_state("pending")
        self.bar.setValue(0)
        self.failure.hide()
        self.log.clear()
        self.start_btn.setEnabled(False)
        self.state.set_flashing(True)
        self.job = FlashJob(plan, self)
        self.job.step_changed.connect(lambda key, st: self.dots[key].set_state(DOT_FOR[st]))
        self.job.progress_changed.connect(lambda f: self.bar.setValue(int(f * 1000)))
        self.job.log_line.connect(self.add_line)
        self.job.succeeded.connect(self.succeeded)
        self.job.failed.connect(self.failed)
        self.job.start()

    def add_line(self, line: str) -> None:
        self.state.add_log(line)
        self.log.appendPlainText(line)

    def finish(self) -> None:
        self.job = None
        self.state.set_flashing(False)
        self.start_btn.setEnabled(True)

    def succeeded(self, result) -> None:
        self.finish()
        self.state.flash_result = result
        self.nav("done")

    def failed(self, advice: str, detail: str) -> None:
        self.finish()
        self.start_btn.setText(_("Try again"))
        self.failure_advice.setText(advice)
        self.failure_detail.setText(detail)
        self.failure.show()
