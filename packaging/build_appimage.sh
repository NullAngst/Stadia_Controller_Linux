#!/usr/bin/env bash
# Builds Stadia_Controller_Linux-<version>-<arch>.AppImage with python-appimage.
#
#   bash packaging/build_appimage.sh [version]
#
# The version defaults to $GITHUB_REF_NAME (the release tag in CI) and a
# leading "v" is dropped. Output goes to dist/. Google's firmware is never
# bundled; the app downloads it on first use.
set -euo pipefail
LC_ALL=C
export LC_ALL

PYTHON_VERSION="3.12"

missing=""
for tool in python3 sed cp grep uname; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
done
if [ -n "$missing" ]; then
    printf 'Missing commands:%s\n' "$missing" >&2
    exit 1
fi

root=$(cd -- "$(dirname -- "$0")/.." && pwd)
version=${1:-${GITHUB_REF_NAME:-0.0.0.dev0}}
version=${version#v}
arch=$(uname -m)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/build_appimage.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT

bash "$root/packaging/compile_translations.sh"

# A copy of the source with the release version stamped in, so the repo stays untouched.
cp -R -- "$root/src" "$root/pyproject.toml" "$root/requirements.txt" "$root/README.md" "$root/LICENSE" "$tmp/"
init="$tmp/src/stadia_controller_linux/__init__.py"
sed "s/^__version__ = .*/__version__ = \"$version\"/" "$init" >"$tmp/init.py"
mv -- "$tmp/init.py" "$init"

python3 -m venv "$tmp/venv"
"$tmp/venv/bin/python" -m pip install --quiet --upgrade pip python-appimage build
"$tmp/venv/bin/python" -m build --wheel --outdir "$tmp/wheel" "$tmp" >/dev/null
wheel=""
for candidate in "$tmp"/wheel/*.whl; do
    wheel=$candidate
done
if [ -z "$wheel" ] || [ ! -f "$wheel" ]; then
    printf 'Wheel build failed\n' >&2
    exit 1
fi

app="$tmp/app"
mkdir -p -- "$app"
{
    grep -v '^#' "$root/requirements.txt" | grep -v '^$'
    printf '%s\n' "$wheel"
} >"$app/requirements.txt"
cp -- "$root/packaging/stadia_controller_linux.desktop" "$app/"
cp -- "$root/packaging/icon.svg" "$app/stadia_controller_linux.svg"
# shellcheck disable=SC2016  # the template placeholder is expanded by python-appimage, not the shell
printf '#! /bin/bash\n{{ python-executable }} -s -m stadia_controller_linux "$@"\n' >"$app/entrypoint.sh"

# python-appimage names its output after the desktop file's Name ("Stadia
# Controller Linux") and packages it through an unquoted shell command, so the
# spaces break the final step. Build the AppDir only, move it to a space-free
# path, then package it with python-appimage's own packaging function.
(
    cd -- "$tmp" || exit 1
    "$tmp/venv/bin/python-appimage" build app --no-packaging -p "$PYTHON_VERSION" "$app"
    built=0
    for dir in "$tmp"/*-"$arch"; do
        [ -d "$dir" ] || continue
        mv -- "$dir" "$tmp/AppDir"
        built=$((built + 1))
    done
    if [ "$built" -ne 1 ]; then
        printf 'Expected one AppDir from python-appimage, found %s\n' "$built" >&2
        exit 1
    fi
    "$tmp/venv/bin/python" -c 'from python_appimage.appimage import build_appimage; build_appimage("AppDir", destination="app.AppImage")'
)
mkdir -p -- "$root/dist"
out="$root/dist/Stadia_Controller_Linux-$version-$arch.AppImage"
mv -- "$tmp/app.AppImage" "$out"
chmod +x -- "$out"
(
    cd -- "$root/dist" || exit 1
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum -- "${out##*/}" >"${out##*/}.sha256"
    else
        shasum -a 256 -- "${out##*/}" >"${out##*/}.sha256"
    fi
)
printf 'Built %s\n' "$out"
