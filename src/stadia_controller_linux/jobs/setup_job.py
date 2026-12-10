"""Runs the Setup page's checks and the udev install or removal off the UI thread."""

from dataclasses import dataclass

from PyQt6.QtCore import QThread, pyqtSignal

from ..core import kernel_support, permissions_check, udev_rules

CHECK = "check"
INSTALL = "install"
REMOVE = "remove"


@dataclass(frozen=True)
class SetupReport:
    rules_installed: bool
    rules_current: bool
    access: list  # list[permissions_check.Line]
    system: list  # list[kernel_support.Check]
    outcome: udev_rules.Outcome | None = None  # set after install or remove


class SetupJob(QThread):
    report = pyqtSignal(object)  # SetupReport

    def __init__(self, action: str = CHECK, parent=None):
        super().__init__(parent)
        self.action = action

    def run(self) -> None:
        outcome = None
        if self.action == INSTALL:
            outcome = udev_rules.install()
        elif self.action == REMOVE:
            outcome = udev_rules.remove()
        self.report.emit(
            SetupReport(
                rules_installed=udev_rules.installed(),
                rules_current=udev_rules.up_to_date(),
                access=permissions_check.check(),
                system=kernel_support.all_checks(),
                outcome=outcome,
            )
        )
