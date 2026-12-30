#!/bin/sh
# Proves the desktop's Bluetooth connection with the real bluetoothd and two emulated controllers: one is the other device.
# It loads a kernel module and changes Bluetooth, so it runs only as root in a virtual machine made for it, which needs
# bluetoothd, bluetoothctl, python and the module hci_vhci. Take a snapshot first.
#
#     blood build radios.main -o "$out/radios"            on the computer that has Blood
#     touch /etc/platelet-radio-trial                     in the virtual machine
#     tools/radios/bluetooth-trial.sh /path/to/radios /path/to/controller.py [people | switch | silent | killed]
set -eu
fail() { echo "trial: FAILED: $1" >&2; exit 1; }
[ "$#" -ge 2 ] && [ -x "$1" ] && [ -f "$2" ] || { echo 'usage: tools/radios/bluetooth-trial.sh RADIOS CONTROLLER [people | switch | silent | killed]' >&2; exit 2; }
systemd-detect-virt --quiet --vm || { echo 'trial: this is not a virtual machine' >&2; exit 2; }
[ "$(id -u)" = 0 ] && [ -e /etc/platelet-radio-trial ] || { echo 'trial: needs root and /etc/platelet-radio-trial' >&2; exit 2; }
[ -z "$(ls /sys/class/bluetooth 2>/dev/null)" ] || { echo 'trial: there is a Bluetooth controller already' >&2; exit 2; }
for program in bluetoothctl python busctl rfkill; do command -v "$program" >/dev/null || { echo "trial: needs $program" >&2; exit 2; }; done

radios=$1 controller=$2 part=${3:-all}
ours=00:AA:01:00:00:01 other=00:AA:01:00:00:02
work=$(mktemp -d /run/bluetooth-trial.XXXXXX)
controller_id= far_id=
clean() { for id in $far_id $controller_id; do kill "$id" 2>/dev/null || :; done; rm -rf "$work"; }
trap clean EXIT
trap 'exit 1' HUP INT TERM

modprobe hci_vhci
mkfifo "$work/control" "$work/far"
python "$controller" "$work/control" >"$work/controller.log" 2>&1 &
controller_id=$!
exec 4<>"$work/far" 5<>"$work/control"

plain() { sed 's/\x1b\[[0-9;]*[A-Za-z]//g'; }
wait_for() { # SECONDS COMMAND...
    left=$(($1 * 5)); shift
    while ! "$@"; do left=$((left - 1)); [ "$left" -gt 0 ] || return 1; sleep 0.2; done
}
has_both() { [ "$(bluetoothctl list 2>/dev/null | grep -c "$ours\|$other")" = 2 ]; }
# What bluetoothctl says of the other device, as our controller knows it.
is() { busctl get-property org.bluez /org/bluez/hci0/dev_00_AA_01_00_00_02 org.bluez.Device1 "$1" 2>/dev/null | grep -qx "b $2"; }
# What it is called can change: bluetoothd asks the device itself once it is connected.
called() { busctl get-property org.bluez /org/bluez/hci0/dev_00_AA_01_00_00_02 org.bluez.Device1 Alias | sed 's/^s "\(.*\)"$/\1/'; }
tell_far() { for line in "$@"; do printf '%s\n' "$line" >&4; sleep 0.2; done; }

# The other device: a mouse with a battery that anybody may pair with.
start_far() {
    [ -z "$far_id" ] || { kill "$far_id" 2>/dev/null || :; wait "$far_id" 2>/dev/null || :; }
    wait_for 10 has_both || fail 'bluetoothd does not have both controllers'
    bluetoothctl --agent auto:NoInputNoOutput <&4 >"$work/far.log" 2>&1 &
    far_id=$!
    sleep 1
    tell_far "select $other" 'system-alias "Test mouse"' 'pairable on' 'menu gatt' 'register-service 0x180f' yes 'register-characteristic 0x2a19 read,notify' 42 \
        register-application back 'menu advertise' 'name on' 'appearance 0x03c2' back 'advertise on'
    wait_for 5 grep -q 'Advertising object registered' "$work/far.log" || { plain <"$work/far.log" | tail -20; fail 'the other device does not advertise'; }
}

# check ENDINGS COMMAND... : radios has to print one of these endings.
check() {
    wanted=$1; shift
    began=$(date +%s)
    line=$(PLATELET_RADIO_TRIAL='virtual machine' "$radios" bluetooth "$@" | tail -1) || :
    echo "$*: $line ($(($(date +%s) - began)) s)"
    case " $wanted " in *" $(expr "$line" : 'Ending\.\([A-Za-z]*\);' || :) "*) ;; *) fail "$* gave '$line', not $wanted" ;; esac
}
# start COMMAND... : the same, but it goes on while other things happen.
start() {
    PLATELET_RADIO_TRIAL='virtual machine' "$radios" bluetooth "$@" >"$work/out" & asking=$!
    case $1 in watch) wait_for 10 grep -q Ready "$work/out" || fail 'nothing is seen' ;; *) wait_for 10 grep -q asked "$work/out" || fail 'nothing is asked' ;; esac
}
ended() { wait "$asking" || :; line=$(tail -1 "$work/out"); echo "  $line"; case $line in "Ending.$1;"*) ;; *) fail "gave '$line', not $1" ;; esac; }
stop() { kill "$asking" 2>/dev/null || :; wait "$asking" 2>/dev/null || :; }
wants() { [ "$part" = all ] || [ "$part" = "$1" ]; }
sees() { wait_for 5 grep -qE "$1" "$work/out" || { cat "$work/out"; fail "never saw $1"; }; }

# The other device calls itself like the computer, because it is one.
echo 'PRETTY_HOSTNAME="Test mouse"' >/etc/machine-info
# Only an enabled service can be started through the bus.
systemctl enable --quiet --now bluetooth
start_far

echo '1. Added: paired, connected, and with what is left in its battery.'
check Confirmed add 'Test mouse'
is Paired true && is Connected true && is Trusted true || fail 'bluetoothd does not show it'
start watch 6
sees 'Test mouse DeviceKind.Mouse connected 42%'
stop

if wants people; then
echo '2. Disconnected and connected again.'
check Confirmed disconnect "$(called)"
is Connected false || fail 'still connected'
check Confirmed connect "$(called)"
is Connected true || fail 'not connected'

echo '3. Another program does it, and it shows.'
start watch 30
sees 'on true; Test mouse DeviceKind.Mouse connected'
bluetoothctl disconnect "$other" >/dev/null || :
sees 'on true; Test mouse DeviceKind.Mouse$'
bluetoothctl connect "$other" >/dev/null || :
sleep 1
[ "$(grep -c 'on true; Test mouse DeviceKind.Mouse connected' "$work/out")" -ge 2 ] || { cat "$work/out"; fail 'the new connection does not show'; }
busctl set-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Powered b false
sees 'on false$'
busctl set-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Powered b true
wait_for 5 sh -c "tail -1 '$work/out' | grep -q 'on true'" || fail 'it does not show as on again'
stop
sed 's/^/  /' "$work/out"
! grep -q 'Mouse [0-9]' "$work/out" || fail 'a battery shows without its device'
fi

if wants switch; then
echo '4. The switch, and one that is blocked.'
check Confirmed power off
check Confirmed power on
check Confirmed power off
rfkill block bluetooth
check Refused power on
rfkill unblock bluetooth
sleep 1
check Confirmed power on

echo '5. Forgotten, and not there to be paired with.'
check Confirmed forget "$(called)"
! is Paired true || fail 'still paired'
tell_far "remove $ours" 'pairable off'
sleep 1
check 'Refused NoAnswer' add 'Test mouse'
! is Paired true || fail 'paired although it was refused'
tell_far 'pairable on'
[ "$part" != all ] || check Confirmed add 'Test mouse'
fi

if wants silent; then
echo '6. It is off: said in time, and not tried again.'
check Confirmed disconnect "$(called)"
echo silent >&5
check NoAnswer connect "$(called)"
echo heard >&5
sleep 3
is Connected false || fail 'connected by itself afterwards'

echo '7. It is removed in the middle of a request.'
echo silent >&5
start connect "$(called)"
sleep 1
bluetoothctl remove "$other" >/dev/null || :
ended NoDevice
echo heard >&5
# It pairs again only once it has forgotten us too.
tell_far "remove $ours"
sleep 1
check Confirmed add 'Test mouse'
fi

if wants killed; then
echo '8. bluetoothd is killed in the middle of a request. A person has it started again.'
is Connected true || check Confirmed connect "$(called)"
check Confirmed disconnect "$(called)"
echo silent >&5
start connect "$(called)"
sleep 1
systemctl kill --signal=KILL bluetooth
ended NoService
echo heard >&5
systemctl reset-failed bluetooth
systemctl start bluetooth
wait_for 10 has_both || fail 'bluetoothd is not back'
sleep 2
is Connected false && is Paired true || fail 'connected by itself afterwards'
start watch 9
systemctl kill --signal=KILL bluetooth
sees 'contact Contact.Lost; on false lost'
wait "$asking"
sed 's/^/  /' "$work/out"
tail -1 "$work/out" | grep -q 'Ready; on true; Test mouse[^;]*$' || fail 'it was not started again'

echo '9. The controller is pulled out.'
start watch 4
kill "$controller_id"; controller_id=
sees 'on false lost'
stop
fi
echo 'trial: everything passed'
