"""Shown when pkexec cannot get administrator rights: the same steps as sudo commands."""

from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QVBoxLayout

from ..core.i18n import _


class ManualCommandsDialog(QDialog):
    def __init__(self, commands: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Run these commands"))
        self.resize(720, 460)
        layout = QVBoxLayout(self)
        intro = QLabel(_("Could not get administrator rights here. Run these commands in a terminal, then press Check again."))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        box = QPlainTextEdit(commands)
        box.setReadOnly(True)
        layout.addWidget(box, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        copy = buttons.addButton(_("Copy"), QDialogButtonBox.ButtonRole.ActionRole)
        copy.clicked.connect(lambda: QApplication.clipboard().setText(commands))
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
