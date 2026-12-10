"""Applies one of the five themes: its stylesheet plus a matching Qt palette.

Each .qss starts with a "palette:" comment. That one line feeds the QPalette,
so drawn widgets (the controller art) match the stylesheet.
"""

import re
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

from ..core.i18n import _

THEME_DIR = Path(__file__).resolve().parent
PALETTE_LINE = re.compile(r"/\*\s*palette:(.*?)\*/", re.S)
ROLES = {
    "window": (QPalette.ColorRole.Window, QPalette.ColorRole.Button, QPalette.ColorRole.AlternateBase),
    "text": (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText),
    "base": (QPalette.ColorRole.Base,),
    "accent": (QPalette.ColorRole.Highlight, QPalette.ColorRole.Link),
    "accent_text": (QPalette.ColorRole.HighlightedText,),
    "muted": (QPalette.ColorRole.PlaceholderText,),
}


def theme_names() -> dict[str, str]:
    return {
        "light": _("Light"),
        "dark": _("Dark"),
        "verdigris": "Verdigris",  # theme names, not translated
        "kawaii_light": "Kawaii Light",
        "kawaii_dark": "Kawaii Dark",
    }


def default_theme() -> str:
    hints = QApplication.styleHints() if QApplication.instance() else None
    if hints is not None and hints.colorScheme() == Qt.ColorScheme.Dark:
        return "dark"
    return "light"


def palette_from(qss: str) -> QPalette:
    palette = QPalette()
    match = PALETTE_LINE.search(qss)
    if not match:
        return palette
    for pair in match.group(1).split():
        key, _sep, value = pair.partition("=")
        for role in ROLES.get(key, ()):
            palette.setColor(role, QColor(value))
    return palette


def apply(app: QApplication, name: str) -> str:
    if name not in theme_names():
        name = "light"
    qss = (THEME_DIR / f"{name}.qss").read_text(encoding="utf-8")
    app.setStyle("Fusion")
    app.setPalette(palette_from(qss))
    app.setStyleSheet(qss)
    return name
