"""What the pages share during one run: the Check result, the log, the flash lock."""

from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from ..core import firmware_catalog
from ..core.session_log import SessionLog
from .settings_store import SettingsStore


class SessionState(QObject):
    log_added = pyqtSignal(str)
    flashing_changed = pyqtSignal(bool)
    check_changed = pyqtSignal()

    def __init__(self, settings: SettingsStore, log: SessionLog):
        super().__init__()
        self.settings = settings
        self.log = log
        self.manifest = firmware_catalog.load_manifest()
        self.check = None  # jobs.check_job.CheckResult
        self.flash_result = None  # jobs.flash_job.FlashResult
        self.flashing = False

    def firmware_folder(self) -> Path:
        return self.settings.firmware_folder() or firmware_catalog.default_folder()

    def firmware_ok(self) -> bool:
        return firmware_catalog.all_ok(self.firmware_folder(), self.manifest)

    def add_log(self, line: str) -> None:
        self.log_added.emit(self.log.write(line))

    def set_check(self, result) -> None:
        self.check = result
        self.check_changed.emit()

    def set_flashing(self, value: bool) -> None:
        self.flashing = value
        self.flashing_changed.emit(value)
