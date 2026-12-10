"""Runs bluetoothctl steps off the UI thread."""

from PyQt6.QtCore import QThread, pyqtSignal

from ..core import bt_pairing
from ..core.errors import StepError

SCAN = "scan"
REFRESH = "refresh"
PAIR = "pair"
REMOVE = "remove"


class PairJob(QThread):
    devices = pyqtSignal(list)  # list[bt_pairing.BtDevice]
    done = pyqtSignal(bool, str)  # ok, message ("" when there is nothing to say)

    def __init__(self, action: str, mac: str = "", parent=None):
        super().__init__(parent)
        self.action = action
        self.mac = mac

    def run(self) -> None:
        try:
            if self.action == SCAN:
                self.devices.emit(bt_pairing.scan())
            elif self.action == REFRESH:
                self.devices.emit(bt_pairing.known())
            elif self.action == PAIR:
                bt_pairing.pair(self.mac)
                self.devices.emit(bt_pairing.known())
            elif self.action == REMOVE:
                bt_pairing.remove(self.mac)
                self.devices.emit(bt_pairing.known())
        except StepError as exc:
            self.done.emit(False, str(exc))
            return
        self.done.emit(True, "")
