"""The frame every page shares: a title, a scrolling body, a button row at the bottom."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget


class Page(QWidget):
    def __init__(self, title: str, state, nav, parent=None):
        super().__init__(parent)
        self.state = state
        self.nav = nav  # nav("check") switches pages
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 20)
        outer.setSpacing(14)
        heading = QLabel(title)
        heading.setObjectName("PageTitle")
        outer.addWidget(heading)

        holder = QWidget()
        self.body = QVBoxLayout(holder)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(12)
        self.body.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(holder)
        outer.addWidget(scroll, 1)

        self.buttons = QHBoxLayout()
        self.buttons.addStretch(1)
        outer.addLayout(self.buttons)

    def text(self, words: str, name: str = "") -> QLabel:
        label = QLabel(words)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        if name:
            label.setObjectName(name)
        self.body.addWidget(label)
        return label

    def button(self, words: str, slot, primary: bool = False, layout=None) -> QPushButton:
        btn = QPushButton(words)
        btn.setProperty("primary", primary)
        btn.clicked.connect(slot)
        (layout if layout is not None else self.buttons).addWidget(btn)
        return btn

    def entered(self) -> None:
        """Called each time the page is shown."""

    def left(self) -> None:
        """Called each time another page is shown."""
