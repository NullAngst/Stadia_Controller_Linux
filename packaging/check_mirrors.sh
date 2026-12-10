#!/usr/bin/env bash
# Downloads every firmware file from every mirror listed in firmware.sha256 and
# checks its SHA-256. Exits non-zero if any mirror is missing a file or serves
# a different one, so a vanished or changed mirror shows up in CI first.
set -euo pipefail
LC_ALL=C
export LC_ALL

missing=""
for tool in curl cut; do
    command -v "$tool" >/dev/null 2>&1 || missing="$missing $tool"
done
if command -v sha256sum >/dev/null 2>&1; then
    hasher="sha256sum"
elif command -v shasum >/dev/null 2>&1; then
    hasher="shasum"
else
    missing="$missing sha256sum"
fi
if [ -n "$missing" ]; then
    printf 'Missing commands:%s\n' "$missing" >&2
    exit 1
fi

if [ -t 1 ]; then
    red=$(printf '\033[31m'); green=$(printf '\033[32m'); reset=$(printf '\033[0m')
else
    red=""; green=""; reset=""
fi

root=$(cd -- "$(dirname -- "$0")/.." && pwd)
manifest="$root/src/stadia_controller_linux/firmware/firmware.sha256"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/check_mirrors.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT

sha256_of() {
    if [ "$hasher" = "sha256sum" ]; then
        sha256sum -- "$1" | cut -d' ' -f1
    else
        shasum -a 256 -- "$1" | cut -d' ' -f1
    fi
}

names=()
hashes=()
mirror_names=()
templates=()
while IFS= read -r line; do
    case $line in
        '# mirror '*)
            read -r _hash _word mirror template <<<"$line"
            mirror_names+=("$mirror")
            templates+=("$template")
            ;;
        '#'* | '') ;;
        *)
            read -r digest name <<<"$line"
            hashes+=("$digest")
            names+=("${name#\*}")
            ;;
    esac
done <"$manifest"

seen=" "
failures=0
for mirror in "${mirror_names[@]}"; do
    case $seen in *" $mirror "*) continue ;; esac
    seen="$seen$mirror "
    for i in "${!names[@]}"; do
        name=${names[$i]}
        state="MISSING"
        for j in "${!templates[@]}"; do
            [ "${mirror_names[$j]}" = "$mirror" ] || continue
            url=${templates[$j]//\{name\}/$name}
            if curl -fsL --max-time 120 -o "$tmp/file" -- "$url"; then
                if [ "$(sha256_of "$tmp/file")" = "${hashes[$i]}" ]; then
                    state="OK"
                    break
                fi
                state="BAD HASH"
            fi
        done
        if [ "$state" = "OK" ]; then
            printf '%sOK%s        %-16s %s\n' "$green" "$reset" "$mirror" "$name"
        else
            printf '%s%-9s%s %-16s %s\n' "$red" "$state" "$reset" "$mirror" "$name"
            failures=$((failures + 1))
        fi
    done
done

if [ "$failures" -gt 0 ]; then
    printf '%s file checks failed. Update firmware.sha256 (see maintenance.md).\n' "$failures" >&2
    exit 1
fi
printf 'Every mirror serves every file with the expected hash.\n'
