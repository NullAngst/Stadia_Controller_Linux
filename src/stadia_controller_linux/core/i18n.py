"""Picks the interface language and provides _() for every user-facing string.

Translations are gettext .mo files compiled from locale/*.po by
packaging/compile_translations.sh. Without them the app runs in English.
"""

import gettext
import os
from pathlib import Path

DOMAIN = "stadia_controller_linux"
LOCALE_DIR = Path(__file__).resolve().parent.parent / "locale"

# Language code -> name in that language. "en" is the source language.
LANGUAGES = {
    "en": "English",
    "ca": "Català",
    "cs": "Čeština",
    "da": "Dansk",
    "de": "Deutsch",
    "en_GB": "English (UK)",
    "es": "Español (España)",
    "es_419": "Español (Latinoamérica)",
    "fi": "Suomi",
    "fr": "Français (France)",
    "fr_CA": "Français (Canada)",
    "hu": "Magyar",
    "it": "Italiano",
    "nl": "Nederlands",
    "nb": "Norsk bokmål",
    "pl": "Polski",
    "pt_PT": "Português (Portugal)",
    "ro": "Română",
    "sk": "Slovenčina",
    "sv": "Svenska",
    "tr": "Türkçe",
}

_translation: gettext.NullTranslations = gettext.NullTranslations()
_current = "en"


def _(text: str) -> str:
    """Translate text into the installed language."""
    return _translation.gettext(text)


def system_language() -> str:
    """Map LC_ALL / LC_MESSAGES / LANG (like de_DE.UTF-8) to one of LANGUAGES."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var, "")
        if value and value not in ("C", "POSIX"):
            return match_language(value)
    return "en"


def match_language(locale_name: str) -> str:
    """Best match for a locale name such as es_MX.UTF-8 or nb_NO."""
    base = locale_name.split(".")[0].split("@")[0]
    lang, _sep, region = base.partition("_")
    if base in LANGUAGES:
        return base
    if lang == "es":
        return "es" if region in ("", "ES") else "es_419"
    if lang == "fr":
        return "fr_CA" if region == "CA" else "fr"
    if lang == "en":
        return "en_GB" if region in ("GB", "IE", "AU", "NZ") else "en"
    if lang in ("no", "nn"):
        return "nb"
    if lang == "pt":
        return "pt_PT"
    return lang if lang in LANGUAGES else "en"


def current() -> str:
    """The language installed right now."""
    return _current


def install(language: str) -> str:
    """Load the translation for language. Returns the language actually used."""
    global _translation, _current
    if language not in LANGUAGES:
        language = "en"
    _translation = gettext.NullTranslations()
    if language != "en":
        try:
            _translation = gettext.translation(DOMAIN, LOCALE_DIR, languages=[language])
        except OSError:
            language = "en"
    _current = language
    return language
