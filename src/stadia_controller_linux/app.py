"""Starts the app: settings, language, theme, log, window."""

import sys

from PyQt6.QtWidgets import QApplication

from . import __version__
from .core import i18n
from .core.session_log import SessionLog
from .themes import theme_loader
from .ui.main_window import MainWindow
from .ui.session_state import SessionState
from .ui.settings_store import SettingsStore


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Stadia Controller Linux")
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("stadia_controller_linux")
    settings = SettingsStore()
    i18n.install(settings.language() or i18n.system_language())
    theme_loader.apply(app, settings.theme() or theme_loader.default_theme())

    log = SessionLog()
    state = SessionState(settings, log)
    state.add_log(f"Stadia Controller Linux {__version__}")
    window = MainWindow(state)
    window.show()
    return app.exec()
