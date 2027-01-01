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
. "$(dirname "$(realpath "$0")")/room.sh"
echo 'n() { echo "$1" >>~/heard; }' >>"$home/.bashrc"; : >"$home/heard"; chown "$name" "$home/heard"
echo freezer >/sys/power/pm_test

arrive() { log_in "$1"; type_ 30 super+enter; soon 8 pgrep -u "$name" -x foot >/dev/null || wrong "$1: no terminal"; sleep 1; }
# heard LETTER WHAT: whether the window in use gets this letter.
heard() { type_ 30 n space "$1" enter; if soon 4 grep -qx "$1" "$home/heard"; then passed "$2"; else wrong "$2: typing reaches nobody"; fi; }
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

arrive 'first login'; heard a 'the terminal has the keyboard'
type_ 20 super+ctrl+l; sleep 1.5; type_ 30 n space b enter; sleep 3.5
! grep -qx b "$home/heard" || wrong 'the terminal heard what was typed on the lock'
unlock; heard c 'a wrong password, then the right one'
type_ 20 super+ctrl+l; sleep 1.5; type_ 20 w r o n g enter; type_ 20 $right; sleep 4; heard d 'the right password typed before the wrong one was refused'
mark; systemctl suspend; slept 'sleep by another program'; unlock; heard e 'back after it'
mark; menu 2; slept 'sleep from the menu'; unlock; heard f 'back after it'
chvt 3; sleep 1; chvt 1; sleep 1.5; heard g 'back from another terminal'
pkill -9 -u "$name" -f 'programs/platelet --session'; if soon 5 is_over; then passed 'a crash ends the login'; else wrong 'a crash leaves the login'; fi
! systemctl --user -M "$name@" show-environment | grep '^WAYLAND_DISPLAY=' >/dev/null || wrong 'a crash leaves its display behind'
arrive 'after a crash'; menu 3; sleep .8; type_ 30 enter; if soon 8 is_over; then passed 'signed out'; else wrong 'no sign-out'; fi
arrive 'after signing out'; setpriv --reuid "$name" --regid "$name" --init-groups env XDG_RUNTIME_DIR="$run" DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" /usr/bin/platelet login --end-session 2>/dev/null
if soon 5 is_over; then passed 'ended from elsewhere'; else wrong 'not ended from elsewhere'; fi
[[ $failed = 0 ]] && echo 'trial: passed'; exit "$failed"
