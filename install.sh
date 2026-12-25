#!/bin/sh
set -eu
umask 022

usage='usage: ./install.sh [remove]

Builds Platelet and installs it, so that every login manager offers it. It asks for your password to
copy the files. "remove" deletes them all again.

  DESTDIR=folder   install into a folder of your own instead, to look at the result'

say() { printf '%s\n' "$*"; }
stop() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

root=${DESTDIR:-}
if [ -n "$root" ]; then mkdir -p "$root"; root=$(cd "$root" && pwd); fi
cd "$(dirname "$0")"
list=usr/lib/platelet/files
ours=src/compositor/platelet/session

if [ -z "$root" ] && [ "$(id -u)" = 0 ] && [ -n "${SUDO_USER:-}" ]; then
    stop "run this without sudo. It asks for your password when it copies the files."
fi
as_root() { if [ -n "$root" ] || [ "$(id -u)" = 0 ]; then "$@"; else sudo "$@"; fi; }

delete() { (cd "$root/" && as_root xargs -r -d '\n' rm -f --); }

add() {
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    trap 'exit 1' HUP INT TERM
    stage=$work/tree
    mkdir -p "$stage/usr/bin" "$stage/usr/share/licenses/platelet" "$stage/usr/lib/platelet"
    say "Building Platelet. This can take a few minutes."
    blood build platelet.main -o "$stage/usr/bin/platelet" || stop "the build failed, so nothing was installed."
    install -Dm644 "$ours/platelet.service" -t "$stage/usr/lib/systemd/user"
    install -Dm644 "$ours/platelet.desktop" -t "$stage/usr/share/wayland-sessions"
    install -Dm644 "$ours/platelet-portals.conf" -t "$stage/usr/share/xdg-desktop-portal"
    cp -R LICENSE licenses/. "$stage/usr/share/licenses/platelet/"
    : > "$stage/$list"
    (cd "$stage" && find . -type f | sed 's|^\./||' | LC_ALL=C sort) > "$work/files"
    cp "$work/files" "$stage/$list"

    while read -r file; do
        if [ -e "$root/$file" ] && ! grep -qFx "$file" "$root/$list" 2>/dev/null; then
            stop "/$file is there already and is not from this installer. Remove it first, for example with your package manager. Nothing was installed."
        fi
    done < "$work/files"
    old=
    if [ -e "$root/$list" ]; then old=$(grep -vFx -f "$work/files" "$root/$list" || true); fi

    { say "$list"; grep -vFx "$list" "$work/files"; } > "$work/order"
    tar -C "$stage" --owner=0 --group=0 -cf "$work/tar" -T "$work/order"
    as_root tar -C "$root/" -xf "$work/tar" || stop "copying failed. Run ./install.sh again, or ./install.sh remove."
    if [ -n "$old" ]; then say "$old" | delete; fi

    say "Platelet is installed. Log out, pick \"Platelet\" in your login manager, and log in."
    say "To see what it said: journalctl --user -b -u platelet"
    say "To remove it: ./install.sh remove"
}

remove() {
    if [ ! -e "$root/$list" ]; then say "Platelet is not installed."; return; fi
    if [ -z "$root" ]; then
        for running in /sys/fs/cgroup/user.slice/user-*.slice/user@*.service/session.slice/platelet.service; do
            if [ -e "$running" ]; then stop "Platelet is running. Log out of it first, then remove it. Nothing was removed."; fi
        done
    fi
    files=$(cat "$root/$list")
    say "$files" | grep -vFx "$list" | delete
    say "$list" | delete
    for folder in usr/lib/platelet usr/share/licenses/platelet; do
        if [ -d "$root/$folder" ]; then as_root find "$root/$folder" -depth -type d -empty -delete; fi
    done
    if [ -z "$root" ] && [ "$(id -u)" != 0 ]; then rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/platelet"; fi
    say "Platelet is removed. If you made settings, they stay in ~/.config/platelet."
}

case "$#${1:-}" in
    0) add ;;
    1remove) remove ;;
    *) say "$usage" >&2; exit 2 ;;
esac
