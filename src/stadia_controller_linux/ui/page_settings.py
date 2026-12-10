"""Settings: language, theme, firmware folder, and the skip-Check escape hatch."""

from pathlib import Path

from PyQt6.QtWidgets import QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QPushButton

from .. import __version__
from ..core import i18n
from ..core.firmware_catalog import default_folder
from ..core.i18n import _
from ..themes import theme_loader
from .page_base import Page


class PageSettings(Page):
    def __init__(self, state, nav):
        super().__init__(_("Settings"), state, nav)
        settings = state.settings
        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(16, 12, 16, 12)

        self.language = QComboBox()
        for code, name in i18n.LANGUAGES.items():
            self.language.addItem(name, code)
        current = i18n.current()
        self.language.setCurrentIndex(max(0, self.language.findData(current)))
        self.language.currentIndexChanged.connect(lambda: settings.set_language(self.language.currentData()))
        form.addRow(_("Language"), self.language)
        form.addRow("", QLabel(_("Restart the app to apply the language.")))

        self.theme = QComboBox()
        for key, name in theme_loader.theme_names().items():
            self.theme.addItem(name, key)
        self.theme.setCurrentIndex(max(0, self.theme.findData(settings.theme() or theme_loader.default_theme())))
        self.theme.currentIndexChanged.connect(self.pick_theme)
        form.addRow(_("Theme"), self.theme)

        folder_row = QHBoxLayout()
        self.folder = QLabel()
        self.folder.setWordWrap(True)
        choose = QPushButton(_("Choose..."))
        choose.clicked.connect(self.choose_folder)
        reset = QPushButton(_("Use default"))
        reset.clicked.connect(lambda: self.set_folder(None))
        folder_row.addWidget(self.folder, 1)
        folder_row.addWidget(choose)
        folder_row.addWidget(reset)
        form.addRow(_("Firmware folder"), folder_row)
        self.body.addWidget(card)

        self.skip = QCheckBox(_("Skip the Check step"))
        self.skip.setChecked(settings.skip_check())
        self.skip.toggled.connect(settings.set_skip_check)
        self.body.addWidget(self.skip)
        self.text(_("Only for a controller that cannot be checked. Uses the retail image, and the result is not confirmed after flashing."), "Muted")
        self.text(_("Version {version}").format(version=__version__), "Muted")
        self.show_folder()

    def pick_theme(self) -> None:
        key = self.theme.currentData()
        self.state.settings.set_theme(key)
        theme_loader.apply(QApplication.instance(), key)

    def choose_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, _("Firmware folder"), str(self.state.firmware_folder()))
        if chosen:
            self.set_folder(Path(chosen))

    def set_folder(self, folder: Path | None) -> None:
        self.state.settings.set_firmware_folder(folder)
        self.show_folder()

    def show_folder(self) -> None:
        folder = self.state.settings.firmware_folder()
        self.folder.setText(str(folder) if folder else _("Default: {path}").format(path=default_folder()))
