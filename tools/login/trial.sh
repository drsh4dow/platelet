#!/bin/bash
# A person's day at the door, with nothing pretended but the hardware: the installed desktop, PAM, systemd and its login service.
# They log in, lock, mistype, suspend, visit another terminal, sign out and come back. What they type into a terminal window
# tells whether the keyboard is theirs. The display is the kernel's vkms, and the processor draws. This installs programs and
# adds a user, so it runs only as root in a virtual machine made for it. That needs systemd, Python 3, Foot, Vulkan's loader
# with lavapipe, and the modules vkms, vgem and uinput. To build card.so takes Vulkan's headers.
#
#     DESTDIR=STAGE ./install.sh && clang -shared -fPIC -o card.so tools/login/card.c     on the computer that has Blood
#     touch /etc/platelet-login-trial                                                     in the virtual machine
#     tools/login/trial.sh STAGE INSTALL.SH CARD.SO                                       in the virtual machine
set -u
[[ $# = 3 && -d $1 && -r $2 && -r $3 ]] || { echo 'usage: tools/login/trial.sh STAGE INSTALL.SH CARD.SO' >&2; exit 2; }
systemd-detect-virt --quiet --vm || { echo 'trial: this is not a virtual machine' >&2; exit 2; }
[[ $(id -u) = 0 && -e /etc/platelet-login-trial ]] || { echo 'trial: needs root and /etc/platelet-login-trial' >&2; exit 2; }
ulimit -c 0; here=$(dirname "$(realpath "$0")"); failed=0 name=resident
passed() { echo "trial: $1"; }
wrong() { echo "trial: FAILED: $1"; failed=1; }
# soon SECONDS COMMAND...
soon() { local end=$((SECONDS + $1)); shift; until "$@"; do ((SECONDS < end)) || return 1; sleep .1; done; }

sh "$2" restore "$1" >/dev/null || exit 1
install -m 755 "$3" /usr/lib/libvulkan_intel.so
modprobe -a vgem vkms uinput; udevadm settle
card=$(basename "$(dirname "$(realpath /sys/class/drm/card*-Virtual-1)")"); node=$(basename /sys/class/drm/renderD*)
# vkms has no place on the PCI bus, by which the desktop knows its cards.
place=0000:00:00.0; event=$(realpath "/sys/class/drm/$card/device/uevent")
{ cat "$event"; echo "PCI_SLOT_NAME=$place"; } >/run/trial-event; mount --bind /run/trial-event "$event"
links=$(realpath "/sys/class/drm/$card") render=$(realpath "/sys/class/drm/$node")
mount -t tmpfs none /sys/bus/pci/devices; mkdir -p "/sys/bus/pci/devices/$place/drm" /dev/dri/by-path
ln -s "$links" "$render" "/sys/bus/pci/devices/$place/drm/"; echo 0x8086 >"/sys/bus/pci/devices/$place/vendor"; echo DRIVER=i915 >"/sys/bus/pci/devices/$place/uevent"
ln -sf "../$node" "/dev/dri/by-path/pci-$place-render"; ln -sf "../$card" "/dev/dri/by-path/pci-$place-card"
useradd -m "$name"; echo "$name:correct horse" | chpasswd; home=/home/$name; run=/run/user/$(id -u "$name")
echo 'n() { echo "$1" >>~/heard; }' >>"$home/.bashrc"; : >"$home/heard"; chown "$name" "$home/heard"
mkfifo /run/trial-hands; python3 -I "$here/hands.py" </run/trial-hands >/run/trial-hands.log 2>&1 & exec 3>/run/trial-hands
soon 10 grep -q ready /run/trial-hands.log || { wrong 'no keyboard'; exit 1; }
echo freezer >/sys/power/pm_test

type_() { echo "keys $*" >&3; }
right='c o r r e c t space h o r s e enter'
is_up() { [[ $(systemctl is-active trial-login) = active && $(systemctl --user -M "$name@" is-active platelet.service 2>/dev/null) = active ]]; }
is_over() { [[ $(systemctl is-active trial-login) != active ]] && ! pgrep -u "$name" -f 'programs/platelet' >/dev/null; }
# As a text terminal logs someone in.
log_in() {
    systemctl stop getty@tty1; systemctl reset-failed trial-login 2>/dev/null
    systemd-run --quiet --unit=trial-login -p User="$name" -p PAMName=login -p TTYPath=/dev/tty1 -p StandardInput=tty-force -p StandardOutput=journal -p StandardError=journal \
        -p UtmpIdentifier=tty1 -p UtmpMode=user -p WorkingDirectory="$home" -p 'Environment=XDG_SEAT=seat0 XDG_VTNR=1 XDG_SESSION_TYPE=tty XDG_SESSION_CLASS=user' /usr/bin/platelet login
    soon 15 is_up || { wrong "$1: no login"; journalctl -b --no-pager -o cat | grep '^platelet: ' | tail -3; exit 1; }
    sleep 2; type_ 30 super+enter; soon 8 pgrep -u "$name" -x foot >/dev/null || wrong "$1: no terminal"
    sleep 1; passed "$1: logged in"
}
# heard LETTER WHAT: whether the window in use gets this letter.
heard() { type_ 30 n space "$1" enter; if soon 4 grep -qx "$1" "$home/heard"; then passed "$2"; else wrong "$2: typing reaches nobody"; fi; }
unlock() { type_ 120 $right; sleep 3.5; }
mark() { mark=$(journalctl -b -n 1 --show-cursor -o cat | sed -n 's/^-- cursor: //p'); }
since() { journalctl -b --no-pager -o short-monotonic --after-cursor="$mark" | sed 's/^\[ *//'; }
has_slept() { since | grep "Operation 'suspend' finished" >/dev/null; }
# slept WHAT: the lock covers a display in far less than the login service's patience of five seconds.
slept() {
    soon 20 has_slept || { wrong "$1: never slept"; return; }
    if since | awk '/The system will suspend now/ {a = $1} /PM: suspend entry/ {b = $1} END {exit !(a && b && b - a < 2)}'; then passed "$1: at once"; else wrong "$1: the desktop held the sleep back"; fi
    sleep 1
}
menu() { echo 'move 20000 -20000' >&3; echo 'move -60 20' >&3; echo click >&3; sleep 1.5; for _ in $(seq "$1"); do type_ 60 down; done; type_ 60 enter; }

log_in 'first login'; heard a 'the terminal has the keyboard'
type_ 20 super+ctrl+l; sleep 1.5; type_ 30 n space b enter; sleep 3.5
! grep -qx b "$home/heard" || wrong 'the terminal heard what was typed on the lock'
unlock; heard c 'a wrong password, then the right one'
type_ 20 super+ctrl+l; sleep 1.5; type_ 20 w r o n g enter; type_ 20 $right; sleep 4; heard d 'the right password typed before the wrong one was refused'
mark; systemctl suspend; slept 'sleep by another program'; unlock; heard e 'back after it'
mark; menu 2; slept 'sleep from the menu'; unlock; heard f 'back after it'
chvt 3; sleep 1; chvt 1; sleep 1.5; heard g 'back from another terminal'
pkill -9 -u "$name" -f 'programs/platelet --session'; if soon 5 is_over; then passed 'a crash ends the login'; else wrong 'a crash leaves the login'; fi
! systemctl --user -M "$name@" show-environment | grep '^WAYLAND_DISPLAY=' >/dev/null || wrong 'a crash leaves its display behind'
log_in 'after a crash'; menu 3; sleep .8; type_ 30 enter; if soon 8 is_over; then passed 'signed out'; else wrong 'no sign-out'; fi
log_in 'after signing out'; setpriv --reuid "$name" --regid "$name" --init-groups env XDG_RUNTIME_DIR="$run" DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" /usr/bin/platelet login --end-session 2>/dev/null
if soon 5 is_over; then passed 'ended from elsewhere'; else wrong 'not ended from elsewhere'; fi
[[ $failed = 0 ]] && echo 'trial: passed'; exit "$failed"
