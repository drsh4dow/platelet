#!/bin/sh
set -eu
umask 022

usage='usage: ./install.sh [restore DIR | remove]

Builds an optional Platelet entry for login managers that list Wayland sessions.
Leaves the previous desktop and login defaults alone. Updates take effect at next login. Log out before removal.
  DESTDIR=DIR ./install.sh   build a complete set in a private folder
  ./install.sh restore DIR   install or roll back from a trusted saved set, without rebuilding
  ./install.sh remove        remove unchanged Platelet files
Set DESTDIR for any operation to use a private destination instead of the system.
For recovery from a frozen session, platelet login --end-session ends Platelet.'

# Also checked in installation.blood. Never take paths or commands from a receipt.
names='usr/bin/platelet
usr/lib/platelet/shell
usr/lib/platelet/auth
usr/lib/platelet/portal
usr/lib/systemd/user/platelet.service
usr/lib/systemd/user/platelet-session.target
usr/lib/systemd/user/platelet-password-agent.service
usr/share/licenses/platelet/LICENSES
usr/share/platelet/fonts/Geist-Regular.ttf
usr/share/platelet/fonts/Geist-Medium.ttf
usr/share/platelet/fonts/Geist-SemiBold.ttf
usr/share/xdg-desktop-portal/platelet-portals.conf
usr/share/xdg-desktop-portal/portals/platelet-sharing.portal
usr/share/xdg-desktop-portal/portals/platelet.portal
usr/lib/platelet/libwgpu_native.so
usr/lib/platelet/files
usr/lib/platelet/settings
usr/share/icons/hicolor/scalable/apps/io.github.drsh4dow.platelet.Files.svg
usr/share/icons/hicolor/scalable/apps/io.github.drsh4dow.platelet.Settings.svg
usr/share/applications/io.github.drsh4dow.platelet.Files.desktop
usr/share/applications/io.github.drsh4dow.platelet.Settings.desktop
usr/share/wayland-sessions/platelet.desktop'
sums=usr/lib/platelet/sums

say() { printf '%s\n' "$*"; }
stop() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

self=$(cd "$(dirname "$0")" && pwd)/install.sh
root=${DESTDIR:-}
if [ -n "$root" ]; then
    mkdir -p -- "$root"
    root=$(cd "$root" && pwd -P)
    [ "$root" != / ] || stop "Choose a private destination."
fi
saved=
if [ "$#" = 2 ] && [ "$1" = restore ]; then
    [ -n "$2" ] && [ -d "$2" ] || stop "Specify the folder of a saved set."
    saved=$(cd "$2" && pwd -P)
    [ "$saved" != / ] && [ "$saved" != "$root" ] || stop "Use a separate saved set."
fi
cd "$(dirname "$self")"

change() {
    if [ -n "$root" ] || [ "$(id -u)" = 0 ]; then DESTDIR=$root sh "$self" --step "$@"; else sudo sh "$self" --step "$@"; fi
}

there() { [ -e "$root/$1" ] || [ -L "$root/$1" ]; }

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

sum() {
    digest=$(sha256sum < "$2/$1") || return 1
    say "${digest%% *}  $1"
}

listed() { plain "$sums" && grep -q "  usr/bin/platelet$" "$root/$sums" && ! grep -qvE "^[0-9a-f]{64}  " "$root/$sums"; }

ours() {
    plain "$1" && listed || return 1
    case $1 in usr/bin/*|usr/lib/platelet/*) mode=755 ;; *) mode=644 ;; esac
    [ "$(stat -c %a "$root/$1")" = "$mode" ] || return 1
    line=$(sum "$1" "$root") || return 1
    grep -qFx -- "$line" "$root/$sums"
}

free() {
    for name in $names $sums; do
        straight "$name" || stop "a folder on the way to /$name is a link. Nothing was installed."
    done
    if there "$sums" && ! listed; then stop "/$sums is already there. Nothing was installed."; fi
    for name in $names; do
        if there "$name" && ! ours "$name"; then
            stop "/$name was changed or belongs to someone else. Save it separately first. Nothing was installed."
        fi
    done
}

# Persist every newly created directory entry as well as the files it will hold.
ensure_folder() {
    at=$root
    rest=$1/
    while [ -n "$rest" ]; do
        parent=${at:-/}
        at=$at/${rest%%/*}
        rest=${rest#*/}
        [ ! -L "$at" ] || stop "Refusing to follow a link at $at."
        if [ ! -d "$at" ]; then
            mkdir "$at"
            sync "$parent"
        fi
    done
}

# Only the compositor launched from the private set can finish an upgrade
# without resolving another installed program at restart or logout.
retained() (
    while read -r pid; do
        case $pid in ''|*[!0-9]*) return 1 ;; esac
        case $(readlink "/proc/$pid/exe") in
            /run/user/*/platelet/programs/platelet) return 0 ;;
        esac
    done < "$1/cgroup.procs"
    return 1
)

# Login and compositor startup hold shared locks until verification completes.
exclusive() {
    straight "$sums" || stop "Refusing a link in the installation path."
    ensure_folder usr/lib/platelet
    exec 9< "$root/usr/lib/platelet"
    flock -xn 9 || stop "Platelet is running or being updated. Log out and retry."
    if [ -z "$root" ]; then
        for running in /sys/fs/cgroup/user.slice/user-*.slice/user@*.service/session.slice/platelet.service; do
            [ -e "$running" ] || continue
            if [ "$1" != put ] || ! retained "$running"; then
                stop "Platelet is running. Log out before changing the installation."
            fi
        done
    fi
}

place() {
    folder=$root/${2%/*}
    ensure_folder "${2%/*}"
    part=$(mktemp "$folder/.platelet.XXXXXX")
    install -m "$3" "$1" "$part"
    sync "$part"
    mv -fT "$part" "$root/$2"
    part=
    sync "$folder"
}

put() {
    stage=$1
    exclusive put
    free
    part=
    scratch=$(mktemp -d)
    trap 'if [ -n "$part" ]; then rm -f "$part"; fi; rm -rf "$scratch"' EXIT
    trap 'exit 1' HUP INT TERM
    # Bound retries to the files actually present plus the incoming set. Keep both
    # removable until every replacement is durable, even when interrupted twice.
    {
        for name in $names; do
            if there "$name"; then sum "$name" "$root"; fi
        done
        cat "$stage/sums"
    } > "$scratch/both"
    place "$scratch/both" "$sums" 644
    for name in $names; do
        case $name in usr/bin/*|usr/lib/platelet/*) mode=755 ;; *) mode=644 ;; esac
        place "$stage/tree/$name" "$name" "$mode"
    done
    for name in $names; do sum "$name" "$root"; done > "$scratch/installed"
    cmp -s "$scratch/installed" "$stage/sums" || stop "The installed set does not match its file list."
    place "$stage/sums" "$sums" 644
}

delete() {
    exclusive delete
    listed || stop "The installed file list changed. Retry."
    kept=
    for name in $names; do
        there "$name" || continue
        if ours "$name"; then
            rm -f "$root/$name"
            sync "$root/${name%/*}"
        else
            kept="$kept /$name"
        fi
    done
    rm -f "$root/$sums"
    sync "$root/usr/lib/platelet"
    for name in "$sums" usr/share/licenses/platelet/LICENSES usr/share/platelet/fonts/Geist-Regular.ttf usr/share/platelet/fonts; do
        if straight "$name"; then rmdir "$root/${name%/*}" 2> /dev/null || true; fi
    done
    if [ -n "$kept" ]; then say "These stay, because they are not what was installed:$kept"; fi
}

build() {
    say "Building Platelet. This can take a few minutes."
    blood build desktop.main -o "$tree/usr/bin/platelet" || stop "the build failed, so nothing was installed."
    for helper in shell auth portal; do
        blood build "$helper.main" -o "$tree/usr/lib/platelet/$helper" || stop "the $helper build failed, so nothing was installed."
    done
    # Both are built in a copy of the workspace, because their toolkit needs our patches.
    # The packages are the ones that tools/toolkit/prepare fetched and patched.
    packages=${BLOOD_PKG_CACHE:-$HOME/.cache/blood/v1/pkgs}
    tools/toolkit/prepare "$work/apps" || stop "the toolkit of Files and Settings cannot be prepared, so nothing was installed."
    for app in files:files preferences:settings; do
        (cd "$work/apps" && BLOOD_CACHE_DIR=$work/apps-store BLOOD_PKG_CACHE=$packages blood build "${app%:*}.main" -o "$tree/usr/lib/platelet/${app#*:}") ||
            stop "the ${app#*:} build failed, so nothing was installed."
        cp src/apps/"${app%:*}"/io.github.drsh4dow.platelet.*.svg "$tree/usr/share/icons/hicolor/scalable/apps/"
        cp src/apps/"${app%:*}"/io.github.drsh4dow.platelet.*.desktop "$tree/usr/share/applications/"
    done
    cp "$work/apps/libwgpu_native.so" "$tree/usr/lib/platelet/" || stop "the graphics library is missing, so nothing was installed."
    ours=src/compositor/platelet/session
    cp "$ours/platelet.service" "$ours/platelet-session.target" "$ours/platelet-password-agent.service" "$tree/usr/lib/systemd/user/"
    cp "$ours/platelet.desktop" "$tree/usr/share/wayland-sessions/"
    cp "$ours/platelet-portals.conf" "$tree/usr/share/xdg-desktop-portal/"
    cp "$ours/platelet-sharing.portal" "$ours/platelet.portal" "$tree/usr/share/xdg-desktop-portal/portals/"
    cp src/shell/shell/fonts/Geist-Regular.ttf src/shell/shell/fonts/Geist-Medium.ttf src/shell/shell/fonts/Geist-SemiBold.ttf "$tree/usr/share/platelet/fonts/" || stop "the fonts are missing, so nothing was installed."
    find LICENSE licenses -type f > "$work/licenses"
    LC_ALL=C sort "$work/licenses" > "$work/sorted"
    while IFS= read -r file; do
        printf '==> %s\n\n' "$file"
        cat "$file"
        printf '\n'
    done < "$work/sorted" > "$tree/usr/share/licenses/platelet/LICENSES"
}

copy_saved() (
    root=$saved
    for name in $names $sums; do
        plain "$name" || stop "Missing file or link in saved set: /$name"
        cp "$saved/$name" "$tree/$name"
    done
)

add() {
    free
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    tree=$work/tree
    for name in $names; do mkdir -p "$tree/${name%/*}"; done
    if [ -n "$saved" ]; then copy_saved; else build; fi
    for name in $names; do
        [ -s "$tree/$name" ] || stop "Empty file: /$name"
        sum "$name" "$tree"
    done > "$work/sums"
    if [ -n "$saved" ]; then
        cmp -s "$work/sums" "$tree/$sums" || stop "The saved set is incomplete or edited. Nothing was installed."
    fi
    change put "$work" || stop "Platelet is not installed completely. Run ./install.sh again, restore a saved set, or run ./install.sh remove."
    if [ -n "$root" ]; then say "Saved the Platelet set in $root."; return; fi
    say "If your login manager lists Wayland sessions, choose Platelet there. Keep your previous desktop available."
    say "From another terminal: platelet login --end-session ends Platelet. Logs: journalctl --user -b -u platelet"
    say "After logout: ./install.sh restore DIR or ./install.sh remove"
}

remove() {
    if ! listed; then say "Platelet is not installed."; return; fi
    change delete
    say "Platelet is removed. Your settings and caches stay in place."
}

if [ "${1:-}" = --step ]; then
    case "$#${2:-}" in
        3put) put "$3" ;;
        2delete) delete ;;
        *) exit 2 ;;
    esac
    exit
fi
if [ -z "$root" ] && [ "$(id -u)" = 0 ] && [ -n "${SUDO_USER:-}" ]; then
    stop "run this without sudo. It asks for your password when it copies the files."
fi
case "$#${1:-}" in
    0|2restore) add ;;
    1remove) remove ;;
    *) say "$usage" >&2; exit 2 ;;
esac
