"""Unlock: the three manual steps, with a live line that flips once the boot ROM shows up."""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QLabel

from ..core import usb_scan
from ..core.device_ids import Mode
from ..core.errors import StepError
from ..core.i18n import _
from .controller_art import ControllerArt
from .page_base import Page
from .status_dot import StatusDot
from .step_card import StepCard


class PageUnlock(Page):
    def __init__(self, state, nav):
        super().__init__(_("Unlock the controller"), state, nav)
        cards = (
            (_("Unplug the controller"), _("If its light comes back on, hold the Stadia button for 4 seconds to turn it off."),
             ControllerArt(cable="unplugged")),
            (_("Hold Menu while plugging in"), _("Keep holding Menu as you plug the cable back in. The light should stay off. If it turns on, unplug and try again."),
             ControllerArt({"menu"}, cable="plugged")),
            (_("Press Menu + Assistant + A + Y together"), _("Press all four at the same time. There is no light or rumble to confirm it."),
             ControllerArt({"menu", "assistant", "a", "y"}, cable="plugged")),
        )
        for number, (title, detail, art) in enumerate(cards, start=1):
            self.body.addWidget(StepCard(number, title, detail, art))
        self.dot = StatusDot()
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.buttons.insertWidget(0, self.dot)
        self.buttons.insertWidget(1, self.status, 1)
        self.next_btn = self.button(_("Next"), lambda: nav("flash"), primary=True)
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.poll)

    def entered(self) -> None:
        self.poll()
        self.timer.start()

    def left(self) -> None:
        self.timer.stop()

    def poll(self) -> None:
        try:
            found = usb_scan.current()
        except StepError as exc:
            self.show_status(False, "bad", str(exc))
            return
        mode = found.mode if found else Mode.NONE
        if mode is Mode.SDP:
            self.show_status(True, "ok", _("Unlocked. The controller is ready to flash."))
        elif mode is Mode.FLASHLOADER:
            self.show_status(True, "ok", _("Unlocked earlier: the flashloader is already running."))
        elif mode is Mode.NORMAL:
            self.show_status(False, "warn", _("The controller is still in normal mode. Unplug it and repeat the steps."))
        else:
            self.show_status(False, "running", _("Waiting for the unlocked controller..."))

    def show_status(self, ready: bool, dot: str, words: str) -> None:
        self.dot.set_state(dot)
        self.status.setText(words)
        self.next_btn.setEnabled(ready)
