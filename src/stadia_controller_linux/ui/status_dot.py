"""A small colored dot whose color comes from the theme: pending, running, ok, warn, bad."""

from PyQt6.QtWidgets import QLabel


class StatusDot(QLabel):
    def __init__(self, state: str = "pending", parent=None):
        super().__init__(parent)
        self.setObjectName("Dot")
        self.setFixedSize(12, 12)
        self.set_state(state)

    def set_state(self, state: str) -> None:
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)
