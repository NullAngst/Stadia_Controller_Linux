"""Setup: firmware download, udev rules, device access, rumble driver, BlueZ."""

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout

from ..core import firmware_catalog, udev_rules
from ..core.firmware_download import Outcome
from ..core.i18n import _
from ..jobs.download_job import DownloadJob
from ..jobs.setup_job import CHECK, INSTALL, REMOVE, SetupJob
from .manual_commands_dialog import ManualCommandsDialog
from .page_base import Page
from .status_dot import StatusDot

OUTCOME_TEXT = {
    Outcome.ALREADY_OK: "ok",
    Outcome.SAVED: "saved",
    Outcome.BAD_HASH: "bad hash on every mirror",
    Outcome.UNREACHABLE: "no mirror reachable",
}


class Row(QFrame):
    """One setup item: a status dot, a heading, detail lines, and its buttons."""

    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("Card")
        outer = QHBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        self.dot = StatusDot()
        outer.addWidget(self.dot)
        column = QVBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("CardTitle")
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        column.addWidget(heading)
        column.addWidget(self.detail)
        self.actions = QHBoxLayout()
        self.actions.addStretch(1)
        column.addLayout(self.actions)
        outer.addLayout(column, 1)

    def show_state(self, state: str, detail: str) -> None:
        self.dot.set_state(state)
        self.detail.setText(detail)


class PageSetup(Page):
    def __init__(self, state, nav):
        super().__init__(_("Set up this computer"), state, nav)
        self.job = None
        self.download = None
        self.rules_ok = False
        self.access_ok = True

        self.firmware = Row(_("Firmware files"))
        self.download_btn = self.button(_("Download firmware"), self.start_download, layout=self.firmware.actions)
        self.rules = Row(_("Device access rules"))
        self.button(_("Show rule text"), self.toggle_rule_text, layout=self.rules.actions)
        self.remove_btn = self.button(_("Remove rules"), lambda: self.run(REMOVE), layout=self.rules.actions)
        self.install_btn = self.button(_("Install rules"), lambda: self.run(INSTALL), layout=self.rules.actions)
        self.rule_text = QPlainTextEdit(udev_rules.rules_text())
        self.rule_text.setReadOnly(True)
        self.rule_text.setMinimumHeight(200)
        self.rule_text.hide()
        self.access = Row(_("Controller access"))
        self.system = Row(_("Rumble and Bluetooth"))
        for widget in (self.firmware, self.rules, self.rule_text, self.access, self.system):
            self.body.addWidget(widget)

        self.recheck_btn = self.button(_("Check again"), lambda: self.run(CHECK))
        self.next_btn = self.button(_("Next"), lambda: nav("check"), primary=True)

    def entered(self) -> None:
        self.show_firmware()
        self.run(CHECK)

    def show_firmware(self) -> None:
        folder = self.state.firmware_folder()
        states = firmware_catalog.states(folder, self.state.manifest)
        bad = [name for name, st in states.items() if st is not firmware_catalog.FileState.OK]
        if bad:
            text = _("{count} of {total} firmware files are missing or damaged.").format(count=len(bad), total=len(states))
            self.firmware.show_state("bad", f"{text}\n{folder}")
        else:
            self.firmware.show_state("ok", _("All firmware files are downloaded and verified.") + f"\n{folder}")
        self.download_btn.setEnabled(bool(bad) and self.download is None)
        self.update_next()

    def start_download(self) -> None:
        self.download_btn.setEnabled(False)
        self.firmware.show_state("running", _("Downloading..."))
        self.download = DownloadJob(self.state.firmware_folder(), self.state.manifest, self)
        self.download.file_done.connect(lambda name, outcome: self.state.add_log(f"Download {name}: {OUTCOME_TEXT[outcome]}"))
        self.download.all_done.connect(self.download_finished)
        self.download.start()

    def download_finished(self, results: dict) -> None:
        self.download = None
        self.show_firmware()
        if any(outcome in (Outcome.BAD_HASH, Outcome.UNREACHABLE) for outcome in results.values()):
            self.firmware.show_state(
                "bad", _("Some files could not be downloaded. Check the internet connection, or pick a folder of your own copies in Settings.")
            )

    def toggle_rule_text(self) -> None:
        self.rule_text.setVisible(not self.rule_text.isVisible())

    def run(self, action: str) -> None:
        if self.job is not None:
            return
        for btn in (self.install_btn, self.remove_btn, self.recheck_btn):
            btn.setEnabled(False)
        self.job = SetupJob(action, self)
        self.job.report.connect(self.show_report)
        self.job.start()

    def show_report(self, report) -> None:
        self.job = None
        for btn in (self.install_btn, self.remove_btn, self.recheck_btn):
            btn.setEnabled(True)
        if report.outcome is not None:
            self.state.add_log(f"udev: exit ok={report.outcome.done}\n{report.outcome.output.strip()}")
            if report.outcome.needs_manual:
                ManualCommandsDialog(udev_rules.manual_commands(), self).exec()
        if report.rules_installed and report.rules_current:
            self.rules.show_state("ok", _("Access rules are installed."))
        elif report.rules_installed:
            self.rules.show_state("warn", _("Access rules are installed but out of date. Install them again."))
        else:
            self.rules.show_state("bad", _("Access rules are not installed. Flashing needs them."))
        self.remove_btn.setEnabled(report.rules_installed)
        self.rules_ok = report.rules_installed

        access = report.access
        worst = "bad" if any(line.ok is False for line in access) else ("ok" if any(line.ok for line in access) else "pending")
        self.access.show_state(worst, "\n".join(line.text for line in access))
        self.access_ok = worst != "bad"

        system = report.system
        level = "bad" if any(c.blocking and not c.ok for c in system) else ("warn" if any(not c.ok for c in system) else "ok")
        self.system.show_state(level, "\n".join(c.text for c in system))
        self.update_next()

    def update_next(self) -> None:
        ready = self.state.firmware_ok() and self.rules_ok and self.access_ok
        self.next_btn.setEnabled(ready)
