#!/bin/bash
# A battery's life, with the real UPower, its rights and the real power profiles. Only the batteries are played, by the
# kernel's own test_power: they drain, charge, run low, fail to answer, get a companion and go. What a person sees is read
# from the display, and what they change is read from the kernel and the services. In the same machine as trial.sh and with
# the same files. That also needs upowerd, polkit, power-profiles-daemon and the modules test_power, overlay and uhid.
#
#     tools/login/battery.sh STAGE INSTALL.SH CARD.SO                                     in the virtual machine
. "$(dirname "$(realpath "$0")")/room.sh"
supply=/sys/devices/virtual/power_supply/test_battery file=/var/lib/upower/history-charge-Test_battery

has() { echo "$2" >"/sys/module/${3:-test_power}/parameters/$1"; }
# A second battery is the same module under another name.
twin() {
    zstdcat "$(modinfo -n test_power)" | python3 -Ic 'import sys; b = sys.stdin.buffer.read().split(b"~Module signature")[0]
for a in b"power", b"battery", b"ac", b"usb": b = b.replace(b"test_" + a, b"twin_" + a)
sys.stdout.buffer.write(b)' >/run/twin.ko; insmod /run/twin.ko
}
# What the played one leaves out: energies, and a charge limit whose percentages come from the udev database.
dress() {
    echo 'SUBSYSTEM=="power_supply", KERNEL=="test_battery", ENV{CHARGE_LIMIT}="75,80"' >/etc/udev/rules.d/99-trial.rules; udevadm control --reload; udevadm trigger --settle "$supply"
    mkdir -p /run/cell; mount -t tmpfs none /run/cell; mkdir /run/cell/more /run/cell/work
    while read -r what much; do echo "$much" >"/run/cell/more/$what"; done <<<$'energy_full 74200000\nenergy_full_design 90000000\nenergy_now 43000000\npower_now 11430000\ncharge_control_start_threshold 0\ncharge_control_end_threshold 100'
    mount -t overlay -o "lowerdir=$supply,upperdir=/run/cell/more,workdir=/run/cell/work" none "$supply"
}
# sees WHAT EXPECTED: what the display shows within four seconds.
look() { seen=$(python3 -I "$here/eye.py" "/dev/dri/$card" 2>&1); [[ $seen = $1 ]]; }
sees() { if soon 4 look "$2"; then passed "$1"; else wrong "$1: $seen"; fi; }
is() { if soon 4 eval "$2"; then passed "$1"; else wrong "$1"; fi; }
press() { type_ 60 "$@"; }
open_menu() { echo 'move 20000 -20000' >&3; echo 'move -90 12' >&3; echo click >&3; echo 'move -20000 20000' >&3; }

mkdir -p /etc/systemd/system/upower.service.d; printf '[Service]\nEnvironment=SYSTEMD_DEVICE_VERIFY_SYSFS=0\n' >/etc/systemd/system/upower.service.d/trial.conf; systemctl daemon-reload
modprobe -a test_power overlay uhid; dress; has ac_online off; has usb_online off; has battery_current 1600; has battery_capacity 58
# A day written down, a point every twelve minutes: from 90% down to 40, up to 80 in three hours, and down again.
systemctl start upower; soon 4 compgen -G "$file*" >/dev/null; systemctl stop upower; file=$(echo "$file"*)
python3 -Ic 'import time
for tenth in range(238, 0, -2):
    hour = tenth / 10
    percent, state = (90 - 50 * (24 - hour) / 12, "discharging") if hour > 12 else (40 + 40 * (12 - hour) / 3, "charging") if hour > 9 else (80 - 22 * (9 - hour) / 9, "discharging")
    print(f"{int(time.time() - hour * 3600)}\t{percent:.3f}\t{state}")' >"$file"

! systemctl is-active --quiet upower power-profiles-daemon || wrong 'the services run already'
log_in 'with nobody to start UPower'; sees 'the sign is there' 'sign battery, card no, *'
open_menu; sees 'the chart has the whole day' 'sign battery, card no, columns 48'
press down enter; is 'the limit reaches the battery' '[[ $(cat $supply/charge_control_end_threshold) = 80 ]]'
press down left enter; is 'power is saved' 'busctl get-property org.freedesktop.UPower.PowerProfiles /org/freedesktop/UPower/PowerProfiles org.freedesktop.UPower.PowerProfiles ActiveProfile | grep -q power-saver'
press esc; has ac_online on; has battery_status charging; sees 'plugged in' 'sign charging, card no, *'
has battery_status not-charging; sees 'the limit holds the charge' 'sign plug, card no, *'
has battery_capacity 100; has battery_status full; sees 'full' 'sign plug, card no, *'
has ac_online off; has battery_status discharging; has battery_capacity 20; sees 'little is left' 'sign alarm, card yes, *'
has battery_status charging; sees 'the plug takes the warning away' 'sign charging, card no, *'
has battery_capacity 40; has battery_status discharging; sees 'on battery again' 'sign battery, card no, *'
type_ 20 super+ctrl+l; sleep 1.5; has battery_capacity 5; sleep 1; look '*'; [[ $seen != *'card yes'* ]] || wrong 'the lock shows the warning'
unlock; sees 'the warning waits behind the lock' 'sign alarm, card yes, *'
systemctl kill -s KILL upower; sees 'UPower crashes, and the warning is back with it' 'sign alarm, card yes, *'
systemctl kill -s STOP upower; has battery_capacity 58; systemctl kill -s CONT upower; sees 'charged while nobody looked' 'sign battery, card no, *'
mkfifo /run/trial-mouse; python3 -I "$here/mouse.py" </run/trial-mouse & exec 4>/run/trial-mouse; echo 3 >&4
is 'a mouse is nearly empty' 'upower -d | grep -A30 "Trial wireless mouse" | grep -q "warning-level: *critical"'; sees 'and that is not the computer' 'sign battery, card no, *'
twin; open_menu; sees 'two batteries have no common day' 'sign battery, card no, columns [0-3]'; press esc
echo 8900000 >"$supply/energy_now"; has battery_capacity 12; has battery_capacity 12 twin_power; sees 'both run low' 'sign alarm, card yes, *'
umount "$supply"; rmmod twin_power & rmmod test_power; wait $!; sees 'the battery is gone, and the warning with it' 'sign none, card no, *'
! journalctl -b --no-pager -o cat | grep -E '^shell: .*(battery|UPower)' || wrong 'the shell complains'

setpriv --reuid "$name" --regid "$name" --init-groups env XDG_RUNTIME_DIR="$run" DBUS_SESSION_BUS_ADDRESS="unix:path=$run/bus" /usr/bin/platelet login --end-session 2>/dev/null; soon 5 is_over || wrong 'no sign-out'
# This one lasts longer without saying where charging ends.
rm /etc/udev/rules.d/99-trial.rules; udevadm control --reload; modprobe test_power; has ac_online off; has usb_online off; has battery_current 1600; systemctl restart upower; systemctl kill -s STOP upower
log_in 'while UPower hangs'; sees 'no sign yet' 'sign none, card no, *'; sleep 32; systemctl kill -s CONT upower; sees 'it goes on, and the sign comes' 'sign battery, card no, *'
open_menu; sleep 1; press down enter; is 'a limit without a percentage' 'grep -q "\[Long_Life\]" /sys/class/power_supply/test_battery/charge_types'
[[ $failed = 0 ]] && echo 'trial: passed'; exit "$failed"
