"""The window: a sidebar of pages and the page area. Locks navigation while flashing."""

from PyQt6.QtWidgets import QHBoxLayout, QListWidget, QMainWindow, QMessageBox, QStackedWidget, QWidget

from ..core.i18n import _
from .page_check import PageCheck
from .page_done import PageDone
from .page_flash import PageFlash
from .page_log import PageLog
from .page_pair import PagePair
from .page_settings import PageSettings
from .page_setup import PageSetup
from .page_test import PageTest
from .page_unlock import PageUnlock
from .page_welcome import PageWelcome


def page_list():
    return (
        ("welcome", _("Welcome"), PageWelcome),
        ("setup", _("Setup"), PageSetup),
        ("check", _("Check"), PageCheck),
        ("unlock", _("Unlock"), PageUnlock),
        ("flash", _("Flash"), PageFlash),
        ("done", _("Done"), PageDone),
        ("pair", _("Pair"), PagePair),
        ("test", _("Test"), PageTest),
        ("log", _("Log"), PageLog),
        ("settings", _("Settings"), PageSettings),
    )


class MainWindow(QMainWindow):
    def __init__(self, state):
        super().__init__()
        self.state = state
        self.setWindowTitle("Stadia Controller Linux")
        self.resize(980, 700)
        central = QWidget()
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(190)
        self.stack = QStackedWidget()
        row.addWidget(self.sidebar)
        row.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.keys = []
        for key, title, cls in page_list():
            self.keys.append(key)
            self.sidebar.addItem(title)
            self.stack.addWidget(cls(state, self.go))
        self.sidebar.currentRowChanged.connect(self.switch)
        state.flashing_changed.connect(lambda busy: self.sidebar.setEnabled(not busy))
        self.sidebar.setCurrentRow(0)

    def go(self, key: str) -> None:
        self.sidebar.setCurrentRow(self.keys.index(key))

    def switch(self, row: int) -> None:
        old = self.stack.currentWidget()
        if old is not None and old is not self.stack.widget(row):
            old.left()
        self.stack.setCurrentIndex(row)
        self.stack.currentWidget().entered()

    def closeEvent(self, event) -> None:
        if self.state.flashing:
            QMessageBox.warning(self, _("Still writing"), _("Firmware is being written. Wait until it finishes."))
            event.ignore()
            return
        self.stack.currentWidget().left()
        event.accept()
