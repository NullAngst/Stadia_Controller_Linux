"""Check: reads the plugged-in controller and decides whether it can be flashed."""

from PyQt6.QtWidgets import QFormLayout, QFrame, QLabel

from ..core.i18n import _
from ..core.serial_rules import Variant
from ..jobs.check_job import CheckJob
from .page_base import Page


class PageCheck(Page):
    def __init__(self, state, nav):
        super().__init__(_("Check the controller"), state, nav)
        self.job = None
        self.text(_("Plug the controller in normally with a USB data cable, then press Check controller."))
        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(16, 12, 16, 12)
        self.fields = {}
        for key, label in (
            ("serial", _("Serial")),
            ("mode", _("Mode")),
            ("build", _("Firmware build")),
            ("battery", _("Battery")),
            ("image", _("Firmware image")),
        ):
            value = QLabel("-")
            self.fields[key] = value
            form.addRow(label, value)
        self.body.addWidget(card)
        self.message = self.text("")

        self.check_btn = self.button(_("Check controller"), self.start)
        self.pair_btn = self.button(_("Go to Pair"), lambda: nav("pair"))
        self.pair_btn.hide()
        self.next_btn = self.button(_("Next"), lambda: nav("unlock"), primary=True)
        self.next_btn.setEnabled(False)

    def start(self) -> None:
        if self.job is not None:
            return
        self.check_btn.setEnabled(False)
        self.message.setText(_("Checking..."))
        self.job = CheckJob(self)
        self.job.finished_check.connect(self.show_result)
        self.job.start()

    def show_result(self, result) -> None:
        self.job = None
        self.check_btn.setEnabled(True)
        self.state.set_check(result)
        info = result.info
        self.fields["serial"].setText(info.serial if info else "-")
        self.fields["mode"].setText((_("Bluetooth mode") if info.bluetooth else _("Wi-Fi mode")) if info else "-")
        self.fields["build"].setText(str(info.build) if info else "-")
        self.fields["battery"].setText(f"{info.battery}%" if info else "-")
        variant = {Variant.PVT: _("Retail (PVT)"), Variant.DVT: _("Early hardware (DVT)")}.get(result.variant, "-")
        self.fields["image"].setText(variant)
        self.message.setText(result.message)
        self.message.setObjectName("" if result.ready else "Warning")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.state.add_log(f"Check: {result.mode.value}, {info}, {result.variant}, ready={result.ready}")
        self.next_btn.setEnabled(result.ready)
        self.pair_btn.setVisible(bool(info and info.bluetooth and not result.ready))
