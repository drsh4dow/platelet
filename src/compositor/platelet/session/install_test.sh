#!/bin/sh
# Installs and removes in folders of its own, with a stand-in for `blood`. Says what went wrong, and ends with 1.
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

new plain
check "installs into a folder that is not there yet" ended 0
for file in "$repo"/install.sh "$repo"/src/compositor/platelet/session/platelet* "$repo"/src/compositor/platelet/session/omarchy/*; do
    check "installs $(basename "$file")" [ -n "$(find "$root" -name "$(basename "$file")" -exec cmp -s "$file" {} \; -print)" ]
done
(cd "$repo" && find LICENSE licenses -type f) > "$work/licenses"
while read -r file; do
    grep -qFx -- "==> $file" "$root/usr/share/licenses/platelet/LICENSES" || check "installs $file" false
done < "$work/licenses"
check "keeps what the licenses say" [ "$(grep -vc '^==> ' "$root/usr/share/licenses/platelet/LICENSES")" -ge "$(cd "$repo" && cat LICENSE $(find licenses -type f) | wc -l)" ]
VERSION=2 run
check "updates" ended 0
check "updates the program" grep -q 2 "$root/usr/bin/platelet"
check "leaves nothing else when it updates" [ "$before" = "$(all)" ]
FAIL=1 VERSION=3 run
check "a failed build says so" says "nothing was installed"
check "a failed build ends with 1" ended 1
check "a failed build changes nothing" grep -q 2 "$root/usr/bin/platelet"
echo other > "$root/usr/bin/other"
run remove
check "removes" ended 0
check "removes all of its own and nothing else" [ "$(all)" = ./usr/bin/other ]
check "removes its folders" gone "$root/usr/lib/platelet"
run remove
check "removing twice is fine" says "not installed"
check "removing twice ends with 0" ended 0

root=$work/omarchy
mkdir -p "$root/etc/greetd"
echo 'command = "/usr/share/omarchy/default/splash/greeter a"' > "$root/etc/greetd/config.toml"
run
check "people read how Omarchy's login screen offers it" says "press F2"
check "whose configuration stays as it is" [ "$(cat "$root/etc/greetd/config.toml")" = 'command = "/usr/share/omarchy/default/splash/greeter a"' ]
DESTDIR=$root "$root/usr/lib/platelet/install.sh" > "$work/said" 2>&1; got=$?
check "what is installed installs nothing" ended 1
check "and says where to" says "Platelet's repository"
DESTDIR=$root "$root/usr/lib/platelet/install.sh" remove > "$work/said" 2>&1; got=$?
check "but removes" ended 0
check "without a trace" [ "$(all)" = ./etc/greetd/config.toml ]
check "nor a folder of its own" gone "$root/usr/lib/platelet"

new edited
echo mine >> "$root/usr/lib/systemd/user/platelet.service"
run
check "an update keeps a file that a person changed" grep -q mine "$root/usr/lib/systemd/user/platelet.service"
check "an update says which" says /usr/lib/systemd/user/platelet.service
run remove
check "removing keeps a file that a person changed" grep -q mine "$root/usr/lib/systemd/user/platelet.service"
check "removing says which" says /usr/lib/systemd/user/platelet.service
check "removing deletes the rest" [ "$(all)" = ./usr/lib/systemd/user/platelet.service ]

new manifest
echo foreign > "$work/foreign"
for name in ../foreign /../foreign usr/bin/other usr/../../foreign; do
    echo "$(sha256sum < "$work/foreign" | cut -d ' ' -f 1)  $name" >> "$root/usr/lib/platelet/sums"
done
cp "$work/foreign" "$root/usr/bin/other"
run remove
check "a list with more names deletes nothing more" [ -e "$work/foreign" ]
check "nor beside the program" [ -e "$root/usr/bin/other" ]

for folder in usr usr/bin usr/lib usr/lib/systemd/user usr/share/licenses/platelet usr/lib/platelet; do
    new neighbour; cp -R "$root" "$work/theirs"; root=$work/theirs; was=$(sums)
    root=$work/neighbour
    mv "$root/$folder" "$work/aside"
    ln -s "$work/theirs/$folder" "$root/$folder"
    run remove
    root=$work/theirs
    check "removing follows no link at $folder" [ "$was" = "$(sums)" ]
    root=$work/neighbour; VERSION=9 run
    check "installing follows no link at $folder" ended 1
    root=$work/theirs
    check "installing changes nothing behind a link at $folder" [ "$was" = "$(sums)" ]
    rm -rf "$work/theirs" "$work/neighbour" "$work/aside"
done

root=$work/taken
mkdir -p "$root/usr/bin" "$root/usr/share/wayland-sessions"
echo packaged > "$root/usr/bin/platelet"
run
check "a program of someone else's stops it" ended 1
check "and it says which" says /usr/bin/platelet
check "and nothing is installed beside it" [ "$(all)" = ./usr/bin/platelet ]
run remove
check "nor is it removed" grep -q packaged "$root/usr/bin/platelet"
rm "$root/usr/bin/platelet"
ln -s nowhere.desktop "$root/usr/share/wayland-sessions/platelet.desktop"
run
check "a link to nowhere is someone else's too" [ "$(all)" = ./usr/share/wayland-sessions/platelet.desktop ]

for folder in install remove; do
    root=$work/foreign-list-$folder
    mkdir -p "$root/usr/lib/platelet"
    echo "someone else's" > "$root/usr/lib/platelet/sums"
    if [ "$folder" = remove ]; then run remove; else run; check "a list of someone else's stops it" ended 1; fi
    check "$folder leaves a list of someone else's alone" grep -q "someone else's" "$root/usr/lib/platelet/sums"
    check "$folder changes nothing beside it" [ "$(all)" = ./usr/lib/platelet/sums ]
done

new link
echo theirs > "$root/usr/share/wayland-sessions/other.desktop"
ln -sf other.desktop "$root/usr/share/wayland-sessions/platelet.desktop"
run remove
check "a link in place of a file stays" [ "$(all)" = "$(printf './usr/share/wayland-sessions/other.desktop\n./usr/share/wayland-sessions/platelet.desktop')" ]

new broken
for folder in usr/bin usr/lib/systemd/user usr/share/licenses/platelet usr/share/xdg-desktop-portal; do
    VERSION=$folder; export VERSION
    chmod u-w "$root/$folder"
    run
    chmod u+w "$root/$folder"
    if [ "$folder" = usr/bin ]; then check "a copy that fails says how to go on" says "Run ./install.sh again"; check "and ends with 1" ended 1; fi
    check "no part of a copy is left in $folder" [ "$before" = "$(all)" ]
    cp -R "$root" "$work/half"; root=$work/half
    run remove
    check "after a copy that failed in $folder everything can be removed" [ -z "$(all)" ]
    rm -rf "$root"; root=$work/broken
done
run
check "and installing again repairs it" [ "$got" = 0 ] && check "with the newest program" grep -q xdg-desktop-portal "$root/usr/bin/platelet"

(cd "$work" && DESTDIR=here "$repo/install.sh" > "$work/said" 2>&1)
check "a folder is meant from where the person is" [ -e "$work/here/usr/bin/platelet" ]
for words in wrong "remove now" --help put delete; do
    DESTDIR=$work/no "$repo/install.sh" $words > "$work/said" 2>&1; got=$?
    check "\`$words\` only shows how to use it" ended 2
done
DESTDIR= FAIL=1 "$repo/install.sh" > "$work/said" 2>&1
check "nobody is asked for a password before the build is done" no says "sudo was asked"
exit $failed
