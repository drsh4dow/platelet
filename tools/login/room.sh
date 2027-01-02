# Sourced by trial.sh, battery.sh and password.sh, as root in a virtual machine made for it: installs the desktop, plays its
# card with the kernel's vkms and the processor, adds a person, and has their keyboard and mouse.
set -u
[[ $# = 3 && -d $1 && -r $2 && -r $3 ]] || { echo "usage: $0 STAGE INSTALL.SH CARD.SO" >&2; exit 2; }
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
mkfifo /run/trial-hands; python3 -I "$here/hands.py" </run/trial-hands >/run/trial-hands.log 2>&1 & exec 3>/run/trial-hands
soon 10 grep -q ready /run/trial-hands.log || { wrong 'no keyboard'; exit 1; }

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
    sleep 2; passed "$1: logged in"
}
unlock() { type_ 120 $right; sleep 3.5; }
