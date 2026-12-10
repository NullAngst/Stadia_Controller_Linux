"""A numbered instruction card: number, title, one line of detail, optional drawing."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout


class StepCard(QFrame):
    def __init__(self, number: int, title: str, detail: str, art=None, parent=None):
        super().__init__(parent)
        self.setObjectName("StepCard")
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 14, 16, 14)
        row.setSpacing(14)

        badge = QLabel(str(number))
        badge.setObjectName("StepNumber")
        badge.setFixedSize(28, 28)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)

        words = QVBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("CardTitle")
        heading.setWordWrap(True)
        body = QLabel(detail)
        body.setObjectName("Muted")
        body.setWordWrap(True)
        words.addWidget(heading)
        words.addWidget(body)
        words.addStretch(1)
        row.addLayout(words, 1)
        if art is not None:
            art.setFixedSize(208, 136)
            row.addWidget(art, 0, Qt.AlignmentFlag.AlignVCenter)
