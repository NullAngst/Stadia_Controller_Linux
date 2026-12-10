"""Every language translates every string and keeps every {placeholder} intact."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from stadia_controller_linux.core import i18n

LOCALE = Path(__file__).resolve().parent.parent / "locale"
POT = LOCALE / "stadia_controller_linux.pot"
PLACEHOLDER = re.compile(r"\{[a-z_]+(?::[^}]*)?\}")


def entries(path: Path) -> dict[str, str]:
    """msgid -> msgstr, single-line entries (the template is written with --no-wrap)."""
    result = {}
    msgid = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith('msgid "'):
            msgid = line[7:-1]
        elif line.startswith('msgstr "') and msgid is not None:
            result[msgid] = line[8:-1]
            msgid = None
    result.pop("", None)
    return result


LANGS = [code for code in i18n.LANGUAGES if code != "en"]


def test_every_language_has_a_po_file():
    for code in LANGS:
        assert (LOCALE / code / "LC_MESSAGES" / "stadia_controller_linux.po").is_file(), code


@pytest.mark.parametrize("code", LANGS)
def test_complete_and_placeholders_kept(code):
    template = entries(POT)
    po = entries(LOCALE / code / "LC_MESSAGES" / "stadia_controller_linux.po")
    for msgid in template:
        assert po.get(msgid), f"{code}: missing {msgid!r}"
        assert sorted(PLACEHOLDER.findall(po[msgid])) == sorted(PLACEHOLDER.findall(msgid)), f"{code}: {msgid!r}"


@pytest.mark.skipif(shutil.which("msgfmt") is None, reason="GNU gettext not installed")
@pytest.mark.parametrize("code", LANGS)
def test_msgfmt_accepts(code, tmp_path):
    po = LOCALE / code / "LC_MESSAGES" / "stadia_controller_linux.po"
    subprocess.run(["msgfmt", "--check", "-o", str(tmp_path / "out.mo"), str(po)], check=True)


@pytest.mark.parametrize(
    ("locale_name", "expected"),
    [
        ("de_DE.UTF-8", "de"),
        ("es_MX.UTF-8", "es_419"),
        ("es_ES.UTF-8", "es"),
        ("fr_CA.UTF-8", "fr_CA"),
        ("fr_BE.UTF-8", "fr"),
        ("pt_BR.UTF-8", "pt_PT"),
        ("nn_NO.UTF-8", "nb"),
        ("en_GB.UTF-8", "en_GB"),
        ("en_US.UTF-8", "en"),
        ("ja_JP.UTF-8", "en"),
    ],
)
def test_locale_matching(locale_name, expected):
    assert i18n.match_language(locale_name) == expected
