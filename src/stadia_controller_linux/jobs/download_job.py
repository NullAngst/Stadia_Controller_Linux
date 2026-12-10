"""Runs the firmware download off the UI thread, one signal per file."""

from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from ..core import firmware_download
from ..core.firmware_catalog import Manifest


class DownloadJob(QThread):
    file_done = pyqtSignal(str, object)  # name, firmware_download.Outcome
    all_done = pyqtSignal(object)  # dict name -> Outcome

    def __init__(self, folder: Path, manifest: Manifest, parent=None):
        super().__init__(parent)
        self.folder = folder
        self.manifest = manifest

    def run(self) -> None:
        results = firmware_download.download_missing(self.folder, self.manifest, report=self.file_done.emit)
        self.all_done.emit(results)
