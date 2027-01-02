#!/bin/sh
# Proves the shell's Wi-Fi connection with the real NetworkManager and two simulated radios: one is the access point.
# It loads a kernel module and changes networks, so it runs only as root in a virtual machine made for it, which needs
# NetworkManager, wpa_supplicant, hostapd, dnsmasq, iw and the module mac80211_hwsim. Take a snapshot first.
#
#     blood build radios.main -o "$out/radios"      on the computer that has Blood
#     touch /etc/platelet-radio-trial               in the virtual machine
#     tools/radios/trial.sh /path/to/radios         in the virtual machine
set -eu
fail() { echo "trial: FAILED: $1" >&2; exit 1; }
[ "$#" = 1 ] && [ -x "$1" ] || { echo 'usage: tools/radios/trial.sh /path/to/radios' >&2; exit 2; }
systemd-detect-virt --quiet --vm || { echo 'trial: this is not a virtual machine' >&2; exit 2; }
[ "$(id -u)" = 0 ] && [ -e /etc/platelet-radio-trial ] || { echo 'trial: needs root and /etc/platelet-radio-trial' >&2; exit 2; }
[ -z "$(ls -d /sys/class/net/*/wireless 2>/dev/null)" ] || { echo 'trial: there is a wireless device already' >&2; exit 2; }
for program in NetworkManager nmcli hostapd dnsmasq iw ip; do command -v "$program" >/dev/null || { echo "trial: needs $program" >&2; exit 2; }; done

radios=$1
right='nine to five'
wrong='five to nine'
saved=/etc/NetworkManager/system-connections
work=$(mktemp -d /run/radio-trial.XXXXXX)
hostapd_id= dnsmasq_id= monitor_id=
clean() {
    for id in $hostapd_id $dnsmasq_id $monitor_id; do kill "$id" 2>/dev/null || :; done
    rm -f /etc/NetworkManager/conf.d/radio-trial.conf
    rm -rf "$work"
}
trap clean EXIT
trap 'exit 1' HUP INT TERM

modprobe mac80211_hwsim radios=2
sleep 1
set -- $(for path in /sys/class/net/*/wireless; do basename "$(dirname "$path")"; done)
[ "$#" = 2 ] || fail "expected two radios, got: $*"
point=$1 ours=$2
printf '[keyfile]\nunmanaged-devices=interface-name:%s\n' "$point" >/etc/NetworkManager/conf.d/radio-trial.conf
systemctl restart NetworkManager
ip address add 10.77.0.1/24 dev "$point"

start_point() { # PASSWORD
    [ -z "$hostapd_id" ] || { kill "$hostapd_id"; wait "$hostapd_id" 2>/dev/null || :; }
    umask 077
    printf 'interface=%s\nssid=Trial\nhw_mode=g\nchannel=1\nwpa=2\nwpa_key_mgmt=WPA-PSK\nrsn_pairwise=CCMP\nwpa_passphrase=%s\n' "$point" "$1" >"$work/hostapd.conf"
    hostapd "$work/hostapd.conf" >"$work/hostapd.log" 2>&1 &
    hostapd_id=$!
    sleep 2
    ip address replace 10.77.0.1/24 dev "$point"
}
start_point "$right"
dnsmasq --keep-in-foreground --port=0 --interface="$point" --bind-interfaces --dhcp-range=10.77.0.10,10.77.0.50,1h --pid-file= --dhcp-leasefile="$work/leases" >"$work/dnsmasq.log" 2>&1 &
dnsmasq_id=$!

# check ENDINGS COMMAND... : radios has to print one of these endings, and never a password.
check() {
    wanted=$1; shift
    line=$(PLATELET_RADIO_TRIAL='virtual machine' "$radios" "$@" 2>"$work/errors") || :
    echo "$*: $line"
    case " $wanted " in *" $(expr "$line" : 'Ending\.\([A-Za-z]*\);' || :) "*) ;; *) fail "$* gave '$line', not $wanted" ;; esac
    case "$line$(cat "$work/errors")" in *"$right"* | *"$wrong"*) fail 'a password was printed' ;; esac
}
on_disk() { grep -rqsF "psk=$1" "$saved"; }
joined() { [ "$(nmcli -g GENERAL.CONNECTION device show "$ours")" = Trial ]; }

journalctl --follow --lines=0 >"$work/journal" 2>&1 &
monitor_id=$!

echo '1. A wrong password for a new network: said, and nothing is left behind.'
printf %s "$wrong" | check WrongPassword join Trial
! on_disk "$wrong" || fail 'the wrong password is on disk'
[ -z "$(nmcli -g NAME connection show | grep -x Trial || :)" ] || fail 'the profile is still there'

echo '2. The right one: joined, and remembered after NetworkManager starts again.'
printf %s "$right" | check Confirmed join Trial
joined || fail 'nmcli does not show it as joined'
on_disk "$right" || fail 'the network was not saved'
systemctl restart NetworkManager
for _ in $(seq 40); do if joined; then break; fi; sleep 1; done
joined || fail 'not joined by itself after a restart'

echo '3. Left, and joined again without a password.'
check Confirmed leave Trial
! joined || fail 'still joined'
check Confirmed join Trial </dev/null

echo '4. The access point has a new password: asked for, mended and saved.'
check Confirmed leave Trial
start_point 'another word'
check WrongPassword join Trial </dev/null
printf %s 'another word' | check Confirmed join Trial
on_disk 'another word' || fail 'the new password was not saved'
! on_disk "$right" || fail 'the old password is still on disk'

echo '5. Forgotten.'
check Confirmed forget Trial
! on_disk 'another word' || fail 'still on disk'

echo '6. NetworkManager is killed, and then restarted, in the middle of a join: said, and not tried again.'
start_point "$right"
sleep 3
for how in 'kill --signal=KILL' restart; do
    kill -STOP "$hostapd_id"
    ( sleep 8; systemctl $how NetworkManager; kill -CONT "$hostapd_id" ) &
    end_id=$!
    # One that is told to stop ends the join first, and says so.
    if [ "$how" = restart ]; then wanted='NoService Refused'; else wanted=NoService; fi
    printf %s "$right" | check "$wanted" join Trial
    wait "$end_id"
    sleep 5
    ! joined || fail 'joined by itself afterwards'
    ! on_disk "$right" || fail 'saved although nobody confirmed it'
done

echo '7. The access point disappears in the middle of a join.'
sleep 3
kill -STOP "$hostapd_id"
( sleep 5; kill -CONT "$hostapd_id"; kill "$hostapd_id" ) &
gone_id=$!
# Which of these it is depends on how soon the next scan is.
printf %s "$right" | check 'NoDevice Refused Unconfirmed' join Trial
wait "$gone_id" || :
hostapd_id=
! on_disk "$right" || fail 'saved although it never worked'

echo '8. The switch.'
check Confirmed wifi off
check Confirmed wifi on

! grep -qF -e "$right" -e "$wrong" -e 'another word' "$work/journal" || fail 'a password is in the journal'
echo 'trial: everything passed'
