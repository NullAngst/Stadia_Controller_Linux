#!/usr/bin/env bash
# Compiles every locale/<lang>/LC_MESSAGES/*.po into the package as a .mo file,
# so the app (and the AppImage built from it) ships all 20 translations.
set -euo pipefail
LC_ALL=C
export LC_ALL

if ! command -v msgfmt >/dev/null 2>&1; then
    printf 'Missing command: msgfmt (install GNU gettext)\n' >&2
    exit 1
fi

root=$(cd -- "$(dirname -- "$0")/.." && pwd)
out="$root/src/stadia_controller_linux/locale"
count=0
for po in "$root"/locale/*/LC_MESSAGES/stadia_controller_linux.po; do
    lang_dir=${po%/LC_MESSAGES/*}
    lang=${lang_dir##*/}
    mkdir -p -- "$out/$lang/LC_MESSAGES"
    msgfmt --check -o "$out/$lang/LC_MESSAGES/stadia_controller_linux.mo" -- "$po"
    count=$((count + 1))
done
printf 'Compiled %s translations into %s\n' "$count" "$out"
