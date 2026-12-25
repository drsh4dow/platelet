#!/bin/sh
set -eu
umask 022

usage='usage: ./install.sh [remove]

Builds Platelet and installs it, so that every login manager offers it. It asks for your password to
copy the files. "remove" deletes them all again, and so does /usr/lib/platelet/install.sh remove.

  DESTDIR=folder   install into a folder of your own instead, to look at the result'

# All that is ever installed or removed. A name that a later version drops must stay in here for `delete`.
names='usr/bin/platelet
usr/lib/platelet/install.sh
usr/lib/platelet/omarchy/Sessions.qml
usr/lib/platelet/omarchy/quickshell
usr/lib/systemd/user/platelet.service
usr/lib/systemd/user/platelet-session.target
usr/share/licenses/platelet/LICENSES
usr/share/wayland-sessions/platelet.desktop
usr/share/xdg-desktop-portal/platelet-portals.conf'
# What each of them was when we installed it. Only what still is that gets replaced or deleted.
sums=usr/lib/platelet/sums

# Omarchy's login screen has no list of sessions, so it can't offer Platelet by itself. greetd's configuration
# names it. With `detour` in front, it runs our `quickshell`, which shows the same screen with Platelet in it.
# If our files are gone, `env` finds the real one, so this line never keeps anyone from logging in.
config=etc/greetd/config.toml
screen=/usr/share/omarchy/default/splash/greeter
detour='env PATH=/usr/lib/platelet/omarchy:$PATH '

say() { printf '%s\n' "$*"; }
stop() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

self=$(cd "$(dirname "$0")" && pwd)/install.sh
root=${DESTDIR:-}
if [ -n "$root" ]; then mkdir -p "$root"; root=$(cd "$root" && pwd -P); fi
cd "$(dirname "$self")"

# Runs one of the functions below that change the system, in a shell of its own: here, `set -e` would not
# hold inside of one whose result is asked for.
change() {
    if [ -n "$root" ] || [ "$(id -u)" = 0 ]; then DESTDIR=$root sh "$self" --step "$@"; else sudo sh "$self" --step "$@"; fi
}

there() { [ -e "$root/$1" ] || [ -L "$root/$1" ]; }

# No folder on the way to the file $1 is a link, so it is where its name says.
straight() {
    way=
    rest=${1%/*}/
    while [ -n "$rest" ]; do
        way=$way/${rest%%/*}
        rest=${rest#*/}
        if [ -L "$root$way" ]; then return 1; fi
    done
}

plain() { straight "$1" && [ -f "$root/$1" ] && [ ! -L "$root/$1" ]; }

sum() { say "$(sha256sum < "$2/$1" | cut -d ' ' -f 1)  $1"; }

# The list is one that this installer wrote.
listed() { plain "$sums" && grep -q "  usr/bin/platelet$" "$root/$sums" && ! grep -qvE "^[0-9a-f]{64}  " "$root/$sums"; }

ours() { plain "$1" && listed && grep -qFx -- "$(sum "$1" "$root")" "$root/$sums"; }

# greetd starts Omarchy's login screen with exactly $1 in front of it.
starts() { plain "$config" && grep -q "^command = \"$1$screen[ \"]" "$root/$config"; }

# Puts $2 there instead of $1, and leaves everything else in the configuration as it is.
lead() {
    starts "$1" || return 0
    part=$(mktemp "$root/${config%/*}/.platelet.XXXXXX")
    cp -p "$root/$config" "$part"
    sed "s|^command = \"$1$screen|command = \"$2$screen|" "$root/$config" > "$part"
    mv -f "$part" "$root/$config"
    part=
}

# Stops unless every name is free or ours.
free() {
    for name in $names $sums; do
        straight "$name" || stop "a folder on the way to /$name is a link, which this installer does not follow. Nothing was installed."
    done
    if there "$sums" && ! listed; then stop "/$sums is there already, and is not what this installer put there. Move it away first. Nothing was installed."; fi
    for name in $names; do
        if there "$name" && ! ours "$name"; then
            stop "/$name is there already, and is not what this installer put there. Move it away first, or remove it with your package manager. Nothing was installed."
        fi
    done
}

# Puts the file $1 in place of $2 in one step, so that a program that runs keeps its own.
place() {
    folder=$root/${2%/*}
    mkdir -p "$folder"
    part=$(mktemp "$folder/.platelet.XXXXXX")
    install -m "$3" "$1" "$part"
    mv -f "$part" "$root/$2"
    part=
}

put() {
    stage=$1
    free
    # Until all are copied, the files of both versions are ours.
    { if there "$sums"; then cat "$root/$sums"; fi; cat "$stage/sums"; } > "$stage/both"
    place "$stage/both" "$sums" 644
    for name in $names; do
        case $name in usr/bin/* | */install.sh | */quickshell) mode=755 ;; *) mode=644 ;; esac
        place "$stage/tree/$name" "$name" "$mode"
    done
    place "$stage/sums" "$sums" 644
    lead '' "$detour"
}

delete() {
    lead "$detour" ''
    kept=
    for name in $names; do
        there "$name" || continue
        if ours "$name"; then rm -f "$root/$name"; else kept="$kept /$name"; fi
    done
    rm -f "$root/$sums"
    for name in usr/lib/platelet/omarchy/quickshell "$sums" usr/share/licenses/platelet/LICENSES; do
        if straight "$name"; then rmdir "$root/${name%/*}" 2> /dev/null || true; fi
    done
    if [ -n "$kept" ]; then say "These stay, because they are not what was installed:$kept"; fi
}

add() {
    [ -f workspace.blood ] || stop "this one can only remove Platelet. To install it, run ./install.sh in Platelet's repository."
    free
    offered=
    if starts "$detour"; then offered=yes; fi
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    trap 'exit 1' HUP INT TERM
    tree=$work/tree
    for name in $names; do mkdir -p "$tree/${name%/*}"; done
    say "Building Platelet. This can take a few minutes."
    blood build platelet.main -o "$tree/usr/bin/platelet" || stop "the build failed, so nothing was installed."
    ours=src/compositor/platelet/session
    cp "$ours/platelet.service" "$ours/platelet-session.target" "$tree/usr/lib/systemd/user/"
    cp "$ours/platelet.desktop" "$tree/usr/share/wayland-sessions/"
    cp "$ours/platelet-portals.conf" "$tree/usr/share/xdg-desktop-portal/"
    cp "$ours/omarchy/Sessions.qml" "$ours/omarchy/quickshell" "$tree/usr/lib/platelet/omarchy/"
    cp install.sh "$tree/usr/lib/platelet/"
    find LICENSE licenses -type f | LC_ALL=C sort | while read -r file; do
        printf '==> %s\n\n' "$file"
        cat "$file"
        printf '\n'
    done > "$tree/usr/share/licenses/platelet/LICENSES"
    for name in $names; do sum "$name" "$tree"; done > "$work/sums"
    change put "$work" || stop "Platelet is not installed completely. Run ./install.sh again, or ./install.sh remove."

    if starts "$detour"; then
        if [ -z "$offered" ]; then say "Platelet is installed. Restart the computer once, so that the login screen offers it."; else say "Platelet is updated."; fi
        say "To use it, log out, press F2 on the login screen so that \"Platelet\" is marked, and log in."
    else
        say "Platelet is installed. Log out, pick \"Platelet\" in your login manager, and log in."
    fi
    say "To see what it said: journalctl --user -b -u platelet"
    say "To remove it: ./install.sh remove, or without this folder: /usr/lib/platelet/install.sh remove"
}

remove() {
    if ! listed && ! starts "$detour"; then say "Platelet is not installed."; return; fi
    if [ -z "$root" ]; then
        for running in /sys/fs/cgroup/user.slice/user-*.slice/user@*.service/session.slice/platelet.service; do
            if [ -e "$running" ]; then stop "Platelet is running. Log out of it first, or run \`systemctl --user stop platelet\`. Nothing was removed."; fi
        done
    fi
    change delete
    if [ -z "$root" ] && [ "$(id -u)" != 0 ]; then
        cache=${XDG_CACHE_HOME:-$HOME/.cache}/platelet
        if [ ! -L "$cache" ]; then rm -f "$cache"/shaders-*; rmdir "$cache" 2> /dev/null || true; fi
    fi
    say "Platelet is removed. If you made settings, they stay in ~/.config/platelet."
}

if [ "${1:-}" = --step ]; then
    shift
    part=
    trap 'if [ -n "$part" ]; then rm -f "$part"; fi' EXIT
    trap 'exit 1' HUP INT TERM
    "$@"
    exit
fi
if [ -z "$root" ] && [ "$(id -u)" = 0 ] && [ -n "${SUDO_USER:-}" ]; then
    stop "run this without sudo. It asks for your password when it copies the files."
fi
case "$#${1:-}" in
    0) add ;;
    1remove) remove ;;
    *) say "$usage" >&2; exit 2 ;;
esac
