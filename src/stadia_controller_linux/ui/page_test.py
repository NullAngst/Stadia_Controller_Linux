"""Test: live buttons and sticks from evdev, plus a rumble button.

The app writes no Steam or SDL config: both already know this controller.
This page shows the input really arrives, before a game is blamed.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QPlainTextEdit

from ..core.i18n import _
from ..core.input_reader import AXES, BUTTONS
from ..jobs.input_job import InputJob
from .controller_art import ControllerArt
from .page_base import Page

MAX_LINES = 200


class PageTest(Page):
    def __init__(self, state, nav):
        super().__init__(_("Test input"), state, nav)
        self.job = None
        self.pressed: set[str] = set()
        self.axes: dict[str, float] = {}
        self.text(_("Plug in or connect the controller, then press Start. Games use the same input."))
        row = QHBoxLayout()
        self.art = ControllerArt()
        self.art.setFixedSize(390, 255)
        row.addWidget(self.art, 0, Qt.AlignmentFlag.AlignTop)
        self.raw = QPlainTextEdit()
        self.raw.setReadOnly(True)
        self.raw.setMaximumBlockCount(MAX_LINES)
        row.addWidget(self.raw, 1)
        self.body.addLayout(row)
        self.status = self.text("", "Muted")
        self.rumble_btn = self.button(_("Rumble"), lambda: self.job and self.job.request_rumble())
        self.rumble_btn.setEnabled(False)
        self.stop_btn = self.button(_("Stop"), self.stop)
        self.stop_btn.setEnabled(False)
        self.start_btn = self.button(_("Start"), self.start, primary=True)

    def start(self) -> None:
        if self.job is not None:
            return
        self.job = InputJob(self)
        self.job.opened.connect(self.opened)
        self.job.events.connect(self.show_events)
        self.job.lost.connect(lambda why: self.status.setText(_("Lost the controller: {reason}").format(reason=why)))
        self.job.finished.connect(self.ended)
        self.job.start()
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)

    def stop(self) -> None:
        if self.job:
            self.job.stop()

    def left(self) -> None:
        self.stop()

    def opened(self, found: bool, can_rumble: bool) -> None:
        if not found:
            self.status.setText(_("No Stadia controller input device found."))
            return
        self.status.setText(_("Reading input.") if can_rumble else _("Reading input. Rumble needs the hid-google-stadiaff driver."))
        self.rumble_btn.setEnabled(can_rumble)

    def show_events(self, events: list) -> None:
        for ev in events:
            if ev.code in BUTTONS:
                (self.pressed.add if ev.value else self.pressed.discard)(BUTTONS[ev.code])
            elif ev.code in AXES:
                self.axes[AXES[ev.code]] = ev.value
            self.raw.appendPlainText(f"{ev.code:<20} {ev.raw}")
        self.art.show_input(set(self.pressed), dict(self.axes))

    def ended(self) -> None:
        self.job = None
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.rumble_btn.setEnabled(False)
