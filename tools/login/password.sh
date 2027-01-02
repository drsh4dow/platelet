#!/bin/bash
# An app needs the admin password: the real polkit, its real agent and pkexec, which runs a program as root once the password
# is right. Nothing is pretended but the hardware. In the same machine as trial.sh and with the same files. That also needs
# polkit, mate-polkit, polkit-gnome, hyprpolkitagent's service, foot and busctl.
#
#     [PART=asking|crashing|choosing] tools/login/password.sh STAGE INSTALL.SH CARD.SO             in the virtual machine
. "$(dirname "$(realpath "$0")")/room.sh"
unit=platelet-password-agent mate=/usr/lib/mate-polkit/polkit-mate-authentication-agent-1 gnome=/usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1
usermod -aG wheel "$name"

as() { setpriv --reuid "$name" --regid "$name" --init-groups env -i HOME="$home" USER="$name" PATH=/usr/bin XDG_RUNTIME_DIR="$run" DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" "$@"; }
is() { if soon "${3:-6}" eval "$2"; then passed "$1"; else wrong "$1"; fi; }
runs() { pgrep -u "$name" -f "^$1" >/dev/null; }
state() { [[ $(as systemctl --user show -P ActiveState "$unit") = "$1" ]]; }
# ask NAME: an app asks for rights. It leaves its name for root if it gets them.
ask() { as systemd-run --user --quiet --collect --unit="ask-$1" -p Slice=app.slice pkexec /usr/bin/touch "/root/granted-$1"; }
asking() { [[ $(as systemctl --user is-active "ask-$1") = active ]]; }
granted() { [[ -e /root/granted-$1 ]]; }
refused() { ! asking "$1" && ! granted "$1"; }
picture() { python3 -I "$here/eye.py" "/dev/dri/$card" "/run/$1.png" >/dev/null 2>&1 && echo "PICTURE $1 $(base64 -w0 "/run/$1.png")"; }
wrong_password() { type_ 30 w r o n g enter; }
opened() { ask "$1"; sleep 2; asking "$1" || wrong "$1: nobody asks"; }

end() { as /usr/bin/platelet login --end-session 2>/dev/null; if soon 8 is_over && ! runs "$1"; then passed "$2"; else wrong "$2"; fi; }

asking_part() {
log_in 'with an agent'; is 'the agent starts with the session' "runs $mate" 8
sleep 1; opened right; picture asked; type_ 30 $right; is 'the right password lets the app go on' 'granted right'
opened mistake; wrong_password; sleep 3.5; picture mistake
if asking mistake && ! granted mistake; then passed 'a wrong password gives nothing'; else wrong 'a wrong password gives something'; fi
type_ 30 $right; is 'the right one after it does' 'granted mistake'
opened cancel; type_ 30 esc; is 'cancel refuses' 'refused cancel'
opened timeout; as systemctl --user stop ask-timeout; sleep 1; picture gone; opened after; type_ 30 $right; is 'the window of an app that gave up is gone' 'granted after && ! granted timeout'

type_ 20 super+ctrl+l; sleep 1.5; ask locked; sleep 2.5; picture locked
asking locked && ! granted locked || wrong 'locked: not waiting'
unlock; picture unlocked; if granted locked; then wrong 'the password of the lock went to the app'; else passed 'asked while locked, it waits'; fi
type_ 30 $right; is 'and the person answers after unlocking' 'granted locked'
end "$mate" 'signed out'
}

crashing_part() {
log_in 'with an agent that crashes'; soon 8 runs "$mate"; sleep 1
opened crash; was=$(pgrep -u "$name" -f "^$mate"); kill -SEGV "$was"; is 'a crash refuses what was asked' 'refused crash'
is 'and the agent is back' "runs $mate && [[ \$(pgrep -u $name -f '^$mate') != $was ]]" 8
sleep 1; opened again; type_ 30 $right; is 'and asks as before' 'granted again'

as systemctl --user start hyprpolkitagent; is "a person's own service takes over" 'state inactive'
as systemctl --user stop hyprpolkitagent
for i in 1 2 3 4 5 6; do as systemctl --user start "$unit"; soon 8 runs "$mate"; pkill -SEGV -u "$name" -f "^$mate"; sleep .3; done; is 'one that always crashes is left alone' 'state failed' 12
as systemctl --user reset-failed "$unit"
as systemctl --user start "$unit"; soon 8 runs "$mate"; end "$mate" 'signing out ends the agent'
}

choosing_part() {
# Above tiles and above a window that has the whole monitor. The same program from elsewhere is a tile like any other.
install -d -o "$name" -g "$name" "$home/.config" "$home/.config/platelet"; echo 'layout = "tiling"' >"$home/.config/platelet/platelet.toml"
program() { as systemd-run --user --quiet --collect --unit="$1" -p Slice=app.slice "${@:2}"; }
log_in 'tiling'; soon 8 runs "$mate"; sleep 1; program beside foot; sleep 1.5
opened tiling; picture tiling; type_ 30 $right; is 'above tiles it has the keyboard' 'granted tiling'
as systemctl --user stop beside; program whole foot --fullscreen; sleep 1.5
opened whole; picture whole; type_ 30 $right; is 'above a fullscreen window too' 'granted whole'
as systemctl --user stop whole "$unit"; program beside foot; program pretender "$mate"; sleep 2; opened pretender; picture pretender
as systemctl --user stop pretender beside; end "$mate" 'signed out'; rm "$home/.config/platelet/platelet.toml"

# The person starts another one themselves.
install -d -o "$name" -g "$name" "$home/.config" "$home/.config/autostart"
printf '[Desktop Entry]\nType=Application\nName=Mine\nExec=%s\n' "$gnome" >"$home/.config/autostart/mine.desktop"
as systemctl --user daemon-reload # systemd is still up from the last session and reads this folder only then
log_in 'with a program of their own'; is 'theirs runs' "runs $gnome"; is 'and Platelet steps aside' "state inactive && ! runs $mate" 8
opened theirs; type_ 30 $right; is 'theirs asks' 'granted theirs'
rm "$home/.config/autostart/mine.desktop"; end "$gnome" 'signed out'

# Named in an override.
install -d -o "$name" -g "$name" "$home/.config/systemd" "$home/.config/systemd/user" "$home/.config/systemd/user/$unit.service.d"
printf '[Service]\nExecStart=\nExecStart=%s\n' "$gnome" >"$home/.config/systemd/user/$unit.service.d/override.conf"; as systemctl --user daemon-reload
log_in 'with an override'; is 'the named one runs' "runs $gnome && ! runs $mate" 8; rm -r "$home/.config/systemd/user/$unit.service.d"; as systemctl --user daemon-reload; end "$gnome" 'signed out'

# None at all.
for file in "$mate" "$gnome" /usr/lib/hyprpolkitagent/hyprpolkitagent /usr/lib/polkit-kde-authentication-agent-1 /usr/bin/lxqt-policykit-agent; do [[ ! -e $file ]] || mv "$file" "$file.away"; done
log_in 'without an agent'; is 'the desktop says so' '[[ -e $home/.local/state/platelet/told-of-no-password-agent ]]' 15; sleep .5; picture missing
state inactive || wrong 'the service did not end well'; ask none; is 'an app is refused' 'refused none'; end nothing 'signed out'
}

for part in ${PART:-asking crashing choosing}; do ${part}_part; done
! journalctl -b --no-pager -o cat | grep -E 'correct horse' || wrong 'the password is in the journal'
[[ $failed = 0 ]] && echo 'trial: passed'; exit "$failed"
