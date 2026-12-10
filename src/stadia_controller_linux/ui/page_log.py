"""Log: this run's log, live, with Copy and Save."""

from PyQt6.QtWidgets import QApplication, QFileDialog, QPlainTextEdit

from ..core.i18n import _
from .page_base import Page


class PageLog(Page):
    def __init__(self, state, nav):
        super().__init__(_("Log"), state, nav)
        path = state.log.path
        self.text(_("Log file: {path}").format(path=path) if path else _("The log is kept in memory only."), "Muted")
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMinimumHeight(320)
        self.body.addWidget(self.view)
        for line in state.log.lines:
            self.view.appendPlainText(line)
        state.log_added.connect(self.view.appendPlainText)
        self.button(_("Copy"), lambda: QApplication.clipboard().setText(state.log.text()))
        self.button(_("Save..."), self.save)

    def save(self) -> None:
        target, _filter = QFileDialog.getSaveFileName(self, _("Save log"), "stadia_controller_linux.log")
        if target:
            with open(target, "w", encoding="utf-8") as handle:
                handle.write(self.state.log.text())
