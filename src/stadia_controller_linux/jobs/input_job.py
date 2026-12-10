"""Reads controller input on a thread for the Test page until stopped."""

from PyQt6.QtCore import QThread, pyqtSignal

from ..core import input_reader


class InputJob(QThread):
    opened = pyqtSignal(bool, bool)  # found, can_rumble
    events = pyqtSignal(list)  # list[input_reader.Event]
    lost = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._stop = False
        self._rumble = False

    def stop(self) -> None:
        self._stop = True

    def request_rumble(self) -> None:
        self._rumble = True

    def run(self) -> None:
        try:
            dev = input_reader.find_device()
        except (ImportError, OSError) as exc:
            self.lost.emit(str(exc))
            return
        if dev is None:
            self.opened.emit(False, False)
            return
        reader = input_reader.Reader(dev)
        self.opened.emit(True, reader.can_rumble())
        try:
            while not self._stop:
                if self._rumble:
                    self._rumble = False
                    reader.rumble()
                batch = reader.read(0.05)
                if batch:
                    self.events.emit(batch)
        except OSError as exc:
            self.lost.emit(str(exc))
        finally:
            reader.close()
