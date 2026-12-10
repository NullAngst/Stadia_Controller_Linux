"""The user's saved choices: language, theme, firmware folder, skip-Check."""

from pathlib import Path

from PyQt6.QtCore import QSettings

ORG = APP = "stadia_controller_linux"


class SettingsStore:
    def __init__(self):
        self.q = QSettings(ORG, APP)

    def language(self) -> str:
        return str(self.q.value("language", "", str))

    def set_language(self, code: str) -> None:
        self.q.setValue("language", code)

    def theme(self) -> str:
        return str(self.q.value("theme", "", str))

    def set_theme(self, name: str) -> None:
        self.q.setValue("theme", name)

    def firmware_folder(self) -> Path | None:
        value = str(self.q.value("firmware_folder", "", str))
        return Path(value) if value else None

    def set_firmware_folder(self, folder: Path | None) -> None:
        self.q.setValue("firmware_folder", str(folder) if folder else "")

    def skip_check(self) -> bool:
        return bool(self.q.value("skip_check", False, bool))

    def set_skip_check(self, value: bool) -> None:
        self.q.setValue("skip_check", value)
