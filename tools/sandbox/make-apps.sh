#!/bin/sh
# Makes the two Flatpak packages of the trial from local files, without a network: a runtime from the machine's own packages
# (GTK 4 and Python) and an app that may use only the display. As root, in the virtual machine of trial.py.
#     make-apps.sh runtime         slow, once for a machine
#     make-apps.sh app APP.PY      fast, installs or replaces org.example.Denied
set -eu
systemd-detect-virt --quiet --vm && [ "$(id -u)" = 0 ] || { echo 'make-apps: only as root in a virtual machine' >&2; exit 2; }
repo=/var/lib/sandbox-trial/repo
work=$(mktemp -d /var/tmp/make-apps.XXXXXX)
trap 'rm -rf "$work"' EXIT
publish() { # KIND NAME FLAGS...
    kind=$1 name=$2; shift 2
    flatpak build-export --disable-sandbox "$@" "$repo" "$work" 1 >/dev/null
    flatpak remote-add --system --if-not-exists --no-gpg-verify trial "$repo"
    flatpak install --system --noninteractive --or-update "--$kind" trial "$name//1"
}
case ${1:-} in
runtime)
    mkdir -p "$work/usr" "$work/files" /var/lib/sandbox-trial
    [ -d "$repo" ] || ostree init --mode=archive --repo="$repo"
    for package in $(pactree -lu gtk4; pactree -lu python-gobject; pactree -lu bash); do pacman -Qql "$package"; done | sort -u >"$work/names"
    # Only what programs need to run: no headers, manuals, translations or static libraries.
    grep -E '^/(usr/(bin|lib|share)|etc/(fonts|ssl|passwd|group|nsswitch.conf))/?' "$work/names" | grep -v '/$' |
        grep -vE '^/usr/(share/(man|doc|info|gtk-doc|locale|i18n|gir-1.0|help|licenses|bash-completion|zsh)|lib/(modules|firmware|systemd|udev|cmake|pkgconfig|gcc))/|\.(a|o|h)$|/__pycache__/|/python3[^/]*/(test|idlelib|ensurepip)/' >"$work/wanted"
    tar -C / --ignore-failed-read -cf - -T "$work/wanted" 2>/dev/null | tar -C "$work" -xf -
    [ ! -d "$work/etc" ] || mv "$work/etc" "$work/usr/etc"
    mkdir -p "$work/usr/etc"
    ln -sfn lib "$work/usr/lib64"
    # What the packages' own install steps made in this machine.
    for made in /usr/lib/girepository-1.0 /usr/share/glib-2.0/schemas/gschemas.compiled /usr/lib/gdk-pixbuf-2.0 /usr/share/mime /usr/share/icons/hicolor /usr/share/fonts; do
        [ ! -e "$made" ] || { mkdir -p "$work$(dirname "$made")"; cp -a "$made" "$work$(dirname "$made")/"; }
    done
    rm -f "$work/names" "$work/wanted"
    printf '[Runtime]\nname=org.example.Base\nruntime=org.example.Base/x86_64/1\nsdk=org.example.Base/x86_64/1\n' >"$work/metadata"
    publish runtime org.example.Base --runtime
    ;;
app)
    mkdir -p "$work/files/bin" "$work/export"
    install -m 755 "$2" "$work/files/bin/app.py"
    printf '[Application]\nname=org.example.Denied\nruntime=org.example.Base/x86_64/1\nsdk=org.example.Base/x86_64/1\ncommand=app.py\n\n[Context]\nsockets=wayland;\n' >"$work/metadata"
    publish app org.example.Denied
    ;;
*) echo 'usage: make-apps.sh runtime | app APP.PY' >&2; exit 2 ;;
esac
