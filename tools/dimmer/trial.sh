#!/bin/sh
# Proves the brightness of displays with the kernel's driver for Apple displays and the real login service. The display is a
# program, `apple-display`, that answers over USB. This loads kernel modules and adds a user, so it runs only as root in a
# virtual machine made for it, which needs systemd, python and the modules dummy_hcd, raw_gadget, appledisplay and vkms.
#
#     blood build dimmer.main -o "$out/dimmer"                       on the computer that has Blood
#     touch /etc/platelet-backlight-trial                            in the virtual machine
#     tools/dimmer/trial.sh /path/to/dimmer /path/to/apple-display   in the virtual machine
set -eu
fail() { echo "trial: FAILED: $1" >&2; exit 1; }
[ "$#" = 2 ] && [ -x "$1" ] && [ -r "$2" ] || { echo 'usage: tools/dimmer/trial.sh /path/to/dimmer /path/to/apple-display' >&2; exit 2; }
systemd-detect-virt --quiet --vm || { echo 'trial: this is not a virtual machine' >&2; exit 2; }
[ "$(id -u)" = 0 ] && [ -e /etc/platelet-backlight-trial ] || { echo 'trial: needs root and /etc/platelet-backlight-trial' >&2; exit 2; }
[ -z "$(ls /sys/class/backlight)" ] || { echo 'trial: there is a backlight already' >&2; exit 2; }

work=$(mktemp -d /run/backlight-trial.XXXXXX)
chmod 755 "$work"
cp "$1" "$work/dimmer"
player=$2 display_id= service_id=
light=/sys/class/backlight/appledisplay0
clean() {
    [ -z "$service_id" ] || kill -CONT "$service_id" 2>/dev/null || :
    [ -z "$display_id" ] || kill "$display_id" 2>/dev/null || :
    systemctl stop backlight-trial-login 2>/dev/null || :
    rm -rf "$work"
}
trap clean EXIT
trap 'exit 1' HUP INT TERM

modprobe -a dummy_hcd raw_gadget appledisplay vkms
useradd --create-home backlight-trial
systemd-run --quiet --unit=backlight-trial-login --property=User=backlight-trial --property=PAMName=login \
    --property=TTYPath=/dev/tty1 --property=StandardInput=tty-force --property=UtmpIdentifier=tty1 --property=UtmpMode=user \
    --property='Environment=XDG_SEAT=seat0 XDG_VTNR=1 XDG_SESSION_TYPE=tty XDG_SESSION_CLASS=user' sleep infinity

# until_true WHAT COMMAND... : waits up to 5 s.
until_true() {
    what=$1; shift
    for _ in $(seq 100); do if "$@" 2>/dev/null; then return; fi; sleep 0.05; done
    fail "never $what"
}
lit() { [ -e "$light/brightness" ]; }
dark() { [ ! -e "$light" ]; }
plug() { # FOLDER LEVEL
    display=$work/$1
    mkdir "$display"
    python3 -B "$player" 0 "$2" "$display" >"$display/errors" 2>&1 &
    display_id=$!
    until_true 'a backlight' lit
}
unplug() { kill "$display_id"; wait "$display_id" 2>/dev/null || :; display_id=; until_true 'unplugged' dark; }
# Without this the next display would get another number, and so another name.
count_anew() { modprobe -r appledisplay; modprobe appledisplay; }

# As the person who is logged in, who may write no file in /sys. The login service looks at where a program runs: in the
# session itself or, like most apps, below the person's own service manager. A program from elsewhere gets nothing.
place=
ours() { sh -c 'echo $$ >"$0/cgroup.procs" && exec "$@"' "$place" env PLATELET_BACKLIGHT_TRIAL='virtual machine' setpriv --reuid=backlight-trial --regid=backlight-trial --init-groups --no-new-privs "$work/dimmer" "$@"; }
# check LINE COMMAND... : dimmer has to print exactly this.
check() {
    wanted=$1; shift
    line=$(ours "$@") || :
    echo "$*: $line"
    [ "$line" = "$wanted" ] || fail "$* gave '$line', not '$wanted'"
}
told() { cat "$display/log" 2>/dev/null || :; }

plug first 100
logged_in() { [ -n "$(loginctl show-seat seat0 --property=ActiveSession --value)" ] && systemctl is-active --quiet "user@$user_id"; }
user_id=$(id -u backlight-trial)
until_true 'a login session' logged_in
slice=/sys/fs/cgroup/user.slice/user-$user_id.slice
session=$slice/session-$(loginctl show-seat seat0 --property=ActiveSession --value).scope
app=$slice/user@$user_id.service/app.slice/backlight-trial.scope
mkdir -p "$app"
place=$session

echo '1. What the kernel says, and a change that the display gets.'
check 'Virtual-1 #1 39%' list
check 'Ending.Confirmed; Virtual-1 #1 60%' set Virtual-1 60
[ "$(told)" = 'set 153' ] && [ "$(cat $light/actual_brightness)" = 153 ] || fail "the display got: $(told)"
check 'no light at Virtual-2; Virtual-1 #1 60%' set Virtual-2 10

echo '2. Another program, and then the button on the display itself.'
ours follow 7 >"$work/seen" &
follow_id=$!
sleep 1
echo 26 >$light/brightness
sleep 1
echo 128 >"$display/button"
wait "$follow_id"
cat "$work/seen"
[ "$(cat "$work/seen")" = "$(printf 'Virtual-1 #1 %s%%\n' 60 10 50)" ] || fail 'not every change was seen'

echo '3. A drag: the display gets the last value and few of the others.'
: >"$display/log"
echo slow >"$display/mood"
check 'Ending.Confirmed; Virtual-1 #1 90%' set Virtual-1 11 22 33 44 55 66 77 88 90
[ "$(told | tail -n 1)" = 'set 230' ] && [ "$(told | wc -l)" -le 2 ] || fail "the display got: $(told)"

echo '4. The display refuses: its own value is shown, although the kernel shows the other one.'
echo refuse >"$display/mood"
check 'Ending.Refused; Virtual-1 #1 90%' set Virtual-1 20
[ "$(cat $light/brightness)" = 51 ] && [ "$(cat $light/actual_brightness)" = 230 ] || fail 'the kernel does something else now'
echo well >"$display/mood"
check 'Ending.Confirmed; Virtual-1 #1 20%' set Virtual-1 20

echo '5. The brightness keys go the same way, and so does an app below the service manager.'
place=$app
check 'key 25%' key brighter
check 'key 20%' key dimmer
[ "$(cat $light/brightness)" = 51 ] || fail "the display is at $(cat $light/brightness)"

service_id=$(systemctl show --property=MainPID --value systemd-logind)
echo '6. Another display takes the place and the name of this one while a change waits: it gets nothing.'
kill -STOP "$service_id"
ours set Virtual-1 5 >"$work/seen" &
set_id=$!
sleep 0.5
unplug
count_anew
plug second 200
wait "$set_id" || :
kill -CONT "$service_id"
cat "$work/seen"
grep -q '^Ending.NoDevice; ' "$work/seen" || fail 'the change did not end with its display'
sleep 1
[ -z "$(told)" ] && [ "$(cat $light/brightness)" = 200 ] || fail "the other display got: $(told)"
check 'Virtual-1 #1 78%' list

echo '7. Unplugged in the middle of a change.'
echo slow >"$display/mood"
ours set Virtual-1 5 >"$work/seen" &
set_id=$!
sleep 0.1
unplug
wait "$set_id" || :
cat "$work/seen"
# Which comes first, the end of the display or that of the transfer, is up to the kernel.
grep -qE '^Ending\.(NoDevice|Refused); ' "$work/seen" || fail 'it did not end'
check 'no lights' list

echo '8. The login service is killed in the middle of a change: said, and not tried again.'
count_anew
plug third 100
kill -STOP "$service_id"
ours set Virtual-1 5 >"$work/seen" &
set_id=$!
sleep 0.5
kill -KILL "$service_id"
service_id=
wait "$set_id" || :
cat "$work/seen"
grep -q '^Ending.NoService; Virtual-1 #1 39%$' "$work/seen" || fail 'it did not end'
until_true 'a new login service' busctl --quiet call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.DBus.Peer Ping
sleep 1
[ -z "$(told)" ] || fail "the display got: $(told)"
check 'Ending.Confirmed; Virtual-1 #1 70%' set Virtual-1 70

echo 'trial: everything passed'
