"""Pair: scan for the controller in pairing mode, then pair, trust and connect it."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QListWidget, QListWidgetItem

from ..core.i18n import _
from ..jobs.pair_job import PAIR, REFRESH, REMOVE, SCAN, PairJob
from .controller_art import ControllerArt
from .page_base import Page
from .step_card import StepCard


class PagePair(Page):
    def __init__(self, state, nav):
        super().__init__(_("Pair over Bluetooth"), state, nav)
        self.job = None
        self.body.addWidget(
            StepCard(1, _("Hold Y + Stadia for 2 seconds"), _("The light flashes orange when the controller is ready to pair. Then press Scan."),
                     ControllerArt({"y", "stadia"}))
        )
        self.list = QListWidget()
        self.list.setObjectName("Devices")
        self.list.setMinimumHeight(120)
        self.list.currentItemChanged.connect(lambda *_a: self.update_buttons())
        self.body.addWidget(self.list)
        self.status = self.text("")
        self.scan_btn = self.button(_("Scan"), lambda: self.run(SCAN))
        self.forget_btn = self.button(_("Forget"), lambda: self.run(REMOVE, self.selected()))
        self.pair_btn = self.button(_("Pair"), lambda: self.run(PAIR, self.selected()), primary=True)
        self.update_buttons()

    def entered(self) -> None:
        self.run(REFRESH)

    def selected(self) -> str:
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else ""

    def run(self, action: str, mac: str = "") -> None:
        if self.job is not None:
            return
        messages = {
            SCAN: _("Scanning for 10 seconds..."),
            PAIR: _("Pairing..."),
            REMOVE: _("Forgetting..."),
            REFRESH: "",
        }
        self.status.setText(messages[action])
        self.job = PairJob(action, mac, self)
        self.job.devices.connect(self.show_devices)
        self.job.done.connect(lambda ok, msg, a=action: self.finished(a, ok, msg))
        self.job.start()
        self.update_buttons()

    def show_devices(self, devices: list) -> None:
        self.list.clear()
        for dev in devices:
            flags = [w for w, on in ((_("paired"), dev.paired), (_("connected"), dev.connected)) if on]
            label = f"{dev.name}  ({dev.mac})" + (f"  {', '.join(flags)}" if flags else "")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, dev.mac)
            self.list.addItem(item)
        if devices:
            self.list.setCurrentRow(0)

    def finished(self, action: str, ok: bool, message: str) -> None:
        self.job = None
        if not ok:
            self.status.setText(message)
        elif action == SCAN and self.list.count() == 0:
            self.status.setText(_("No Stadia controller found. Check that the light is flashing orange and scan again."))
        elif action == PAIR:
            self.status.setText(_("Paired and connected. The light should turn solid white."))
        else:
            self.status.setText("")
        self.state.add_log(f"Bluetooth {action}: ok={ok} {message}")
        self.update_buttons()

    def update_buttons(self) -> None:
        idle = self.job is None
        self.scan_btn.setEnabled(idle)
        self.pair_btn.setEnabled(idle and bool(self.selected()))
        self.forget_btn.setEnabled(idle and bool(self.selected()))
