#!/bin/sh
# What the tests of install.sh share: it runs in folders of its own, with a stand-in for `blood`. They say what went
# wrong, and end with 1 then.
set -u
repo=$(cd "$(dirname "$0")/../../../.." && pwd)
work=$(mktemp -d)
trap 'chmod -R u+w "$work"; rm -rf "$work"' EXIT
mkdir "$work/bin"
cat > "$work/bin/blood" <<'STANDIN'
#!/bin/sh
[ -z "${FAIL:-}" ] || exit 1
echo "program $VERSION" > "$4"
chmod 755 "$4"
STANDIN
printf '#!/bin/sh\necho "sudo was asked"\nexit 1\n' > "$work/bin/sudo"
chmod +x "$work/bin/blood" "$work/bin/sudo"
PATH=$work/bin:$PATH
VERSION=1
export PATH VERSION
failed=0

run() { DESTDIR=$root "$repo/install.sh" "$@" > "$work/said" 2>&1; got=$?; }
new() { root=$work/$1; run; before=$(all); }
all() { (cd "$root" && find . \( -type f -o -type l \) | LC_ALL=C sort); }
sums() { (cd "$root" && find . -type f -exec sha256sum {} + | LC_ALL=C sort); }
check() {
    what=$1; shift
    if "$@"; then return; fi
    echo "WRONG: $what"; sed 's/^/    /' "$work/said"; failed=1
}
says() { grep -q -- "$1" "$work/said"; }
no() { ! "$@"; }
gone() { [ ! -e "$1" ] && [ ! -L "$1" ]; }
ended() { [ "$got" = "$1" ]; }
