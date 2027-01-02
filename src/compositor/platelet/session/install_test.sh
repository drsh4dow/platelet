#!/bin/sh
# Installs and removes in folders of its own, with stand-ins for `blood` and for tools/toolkit/prepare. Says what went wrong, and ends with 1.
# The parts share nothing but the stand-ins, so they run at the same time. With arguments only the parts they name.
set -u
repo=$(cd "$(dirname "$0")/../../../.." && pwd)
# The installer waits for the disk after each folder. In memory that takes no time.
if [ -w /dev/shm ]; then export TMPDIR=/dev/shm; fi
sh "$repo/src/compositor/platelet/session/cleanup_test.sh" || exit 1
base=$(mktemp -d) || exit 1
trap 'chmod -R u+w "$base"; rm -rf "$base"' EXIT
work=$base
mkdir "$work/bin"
cat > "$work/bin/blood" <<'STANDIN'
#!/bin/sh
[ -z "${FAIL:-}" ] || exit 1
[ "${FAIL_ENTRY:-}" != "$2" ] || exit 1
echo "program $VERSION" > "$4"
chmod 755 "$4"
STANDIN
# What the installer reads of the checkout, so that the toolkit can be a stand-in too.
checkout=$repo
repo=$base/repo
mkdir -p "$repo/src/compositor/platelet" "$repo/src/shell/shell" "$repo/tools/toolkit"
cp -R "$checkout/install.sh" "$checkout/LICENSE" "$checkout/licenses" "$repo/"
cp -R "$checkout/src/compositor/platelet/session" "$repo/src/compositor/platelet/"
cp -R "$checkout/src/shell/shell/fonts" "$repo/src/shell/shell/"
for app in files preferences; do
    mkdir -p "$repo/src/apps/$app"
    cp "$checkout/src/apps/$app"/*.desktop "$checkout/src/apps/$app"/*.svg "$repo/src/apps/$app/"
done
cat > "$repo/tools/toolkit/prepare" <<'STANDIN'
#!/bin/sh
[ "${FAIL_ENTRY:-}" != toolkit ] || exit 1
mkdir "$1"
[ "${FAIL_ENTRY:-}" = library ] || echo "library $VERSION" > "$1/libwgpu_native.so"
STANDIN
chmod +x "$repo/tools/toolkit/prepare"
printf '#!/bin/sh\necho "sudo was asked"\nexit 1\n' > "$work/bin/sudo"
chmod +x "$work/bin/blood" "$work/bin/sudo"
PATH=$work/bin:$PATH
VERSION=1
export PATH VERSION
failed=0

run() { DESTDIR=$root "$repo/install.sh" "$@" > "$work/said" 2>&1; got=$?; }
new() { root=$work/$1; run; before=$(all); }
all() { (cd "$root" && find . \( -type f -o -type l \) | LC_ALL=C sort); }
# An inherited umask must not turn an installed program into a local edit.
copy_set() { (umask 077; cp -R --preserve=mode "$1" "$2") || exit 1; }
sums() { (cd "$root" && find . -type f -printf '%m %p\n' -exec sha256sum {} + | LC_ALL=C sort); }
check() {
    what=$1; shift
    if "$@"; then return; fi
    echo "WRONG: $what"; sed 's/^/    /' "$work/said"; failed=1
}
says() { grep -q -- "$1" "$work/said"; }
no() { ! "$@"; }
gone() { [ ! -e "$1" ] && [ ! -L "$1" ]; }
ended() { [ "$got" = "$1" ]; }

part_plain() {
new plain
check "installs into a folder that is not there yet" ended 0
for file in "$repo"/src/compositor/platelet/session/platelet*; do
    check "installs $(basename "$file")" [ -n "$(find "$root" -name "$(basename "$file")" -exec cmp -s "$file" {} \; -print)" ]
done
for weight in Regular Medium SemiBold; do
    check "installs the font Geist $weight for everyone to read" cmp -s "$repo/src/shell/shell/fonts/Geist-$weight.ttf" "$root/usr/share/platelet/fonts/Geist-$weight.ttf"
    check "Geist $weight is not a program" [ "$(stat -c %a "$root/usr/share/platelet/fonts/Geist-$weight.ttf")" = 644 ]
done
for app in files:Files preferences:Settings; do
    id=io.github.drsh4dow.platelet.${app#*:}
    for file in applications/$id.desktop icons/hicolor/scalable/apps/$id.svg; do
        check "installs $file" cmp -s "$repo/src/apps/${app%:*}/${file##*/}" "$root/usr/share/$file"
        check "$file is not a program" [ "$(stat -c %a "$root/usr/share/$file")" = 644 ]
    done
    entry=$root/usr/share/applications/$id.desktop
    word=$(printf %s "${app#*:}" | tr A-Z a-z)
    program=/usr/lib/platelet/$word
    check "${app#*:} starts from what the login keeps" grep -qx "Exec=/usr/bin/platelet $word" "$entry"
    check "${app#*:} starts a program that is there" [ -x "$root$program" -a -x "$root/usr/bin/platelet" ]
    check "${app#*:} is looked for where it is" grep -qx "TryExec=$program" "$entry"
    check "$id.svg is the picture of ${app#*:}" grep -qx "Icon=$id" "$root/usr/share/applications/$id.desktop"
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
check "updates the graphics library" grep -qx "library 2" "$root/usr/lib/platelet/libwgpu_native.so"
was=$(sums)
for entry in desktop.main shell.main auth.main portal.main files.main preferences.main toolkit library; do
    FAIL_ENTRY=$entry VERSION=3 run
    check "without $entry nothing is installed" ended 1
    check "without $entry it says so" says "nothing was installed"
    check "without $entry nothing changes" [ "$(sums)" = "$was" ]
done
echo other > "$root/usr/bin/other"
run remove
check "removes" ended 0
check "removes all of its own and nothing else" [ "$(all)" = ./usr/bin/other ]
check "removes its folders" gone "$root/usr/lib/platelet"
check "removes the folders of its fonts" gone "$root/usr/share/platelet"
run remove
check "removing twice is fine" says "not installed"
check "removing twice ends with 0" ended 0
}

part_rollback() {
# Reuse the exact artifacts in both directions. A failed build must not affect restoration.
VERSION=before
new saved
for helper in shell auth portal files settings libwgpu_native.so; do
    check "installs executable $helper" [ -x "$root/usr/lib/platelet/$helper" ]
done
check "saved program is the previous version" grep -qx "program before" "$root/usr/bin/platelet"
original=$(sums)
VERSION=after
new destination
check "destination program is the new version" grep -qx "program after" "$root/usr/bin/platelet"
updated=$(sums)
echo other > "$root/usr/share/wayland-sessions/other.desktop"
FAIL=1 run restore "$work/saved"
check "restores without rebuilding" ended 0
check "other login choice survives rollback" grep -q other "$root/usr/share/wayland-sessions/other.desktop"
rm "$root/usr/share/wayland-sessions/other.desktop"
check "every file is rolled back" [ "$(sums)" = "$original" ]
run
check "every file upgrades again" [ "$(sums)" = "$updated" ]
# At each replace boundary an interrupted upgrade has the union receipt and a
# prefix of the new files. Restore without needing a compiler or a working login.
copy_set "$work/saved" "$work/interrupted"
cat "$work/destination/usr/lib/platelet/sums" >> "$work/interrupted/usr/lib/platelet/sums" || exit 1
# Include the boundary after publishing both receipts, before the first replacement.
echo > "$work/names"
cut -c67- "$work/destination/usr/lib/platelet/sums" >> "$work/names" || exit 1
count=0
while IFS= read -r file; do
    if [ -n "$file" ]; then
        cp --preserve=mode "$work/destination/$file" "$work/interrupted/$file" || exit 1
    else
        file="publishing the receipt"
    fi
    count=$((count + 1))
    copy_set "$work/interrupted" "$work/repair-$count"
    (
        failed=0
        saved=$work/saved
        root=$work/repair-$count
        work=$work/said-$count
        mkdir "$work"
        FAIL=1 run restore "$saved"
        check "rollback after $file" ended 0
        check "complete saved set after $file" [ "$(sums)" = "$original" ]
        rm -rf "$root"
        [ "$failed" = 0 ] || touch "$work/../wrong-$count"
    ) &
    [ $((count % 4)) != 0 ] || wait
done < "$work/names"
wait
[ -z "$(find "$work" -maxdepth 1 -name 'wrong-*')" ] || failed=1
check "tries every place where an update can stop" [ "$count" = 23 ]
# Even a matching digest in the union receipt cannot authorize a mode change.
root=$work/interrupted
chmod 700 "$root/usr/bin/platelet" || exit 1
changed=$(sums)
FAIL=1 run restore "$work/saved"
check "rollback refuses a locally restricted program" ended 1
check "rollback identifies the restricted program" says /usr/bin/platelet
check "rollback leaves the entire edited installation alone" [ "$(sums)" = "$changed" ]
root=$work/destination
echo edit >> "$work/saved/usr/lib/platelet/auth"
run restore "$work/saved"
check "refuses a mixed saved set" ended 1
check "mixed set changes nothing" [ "$(sums)" = "$updated" ]
rm "$work/saved/usr/lib/platelet/auth"
run restore "$work/saved"
check "refuses an incomplete saved set" ended 1
check "incomplete set changes nothing" [ "$(sums)" = "$updated" ]
(
    exec 8< "$root/usr/lib/platelet"
    flock -sn 8 || exit 1
    VERSION=blocked run
    [ "$got" = 1 ] || exit 1
    run remove
    [ "$got" = 1 ] || exit 1
    [ "$(sums)" = "$updated" ]
) || check "login validation prevents update and removal" false
VERSION=1
}

part_changed() {
new retained
(
    exec 7< "$root/usr/lib/platelet/shell" 8< "$root/usr/lib/platelet/auth"
    VERSION=2 run
    [ "$got" = 0 ] && [ "$(cat <&7)" = "program 1" ] && [ "$(cat <&8)" = "program 1" ] &&
        grep -qx 'program 2' "$root/usr/lib/platelet/shell" && grep -qx 'program 2' "$root/usr/lib/platelet/auth"
) || check "updates preserve the open shell and authentication pair" false

new mode
chmod 644 "$root/usr/lib/platelet/auth"
run
check "an update refuses a locally disabled helper" ended 1
run remove
check "removal preserves a locally disabled helper" [ "$(all)" = ./usr/lib/platelet/auth ]

# A program that is gone comes back. One that somebody changed is theirs until they move it away.
new apps
for app in files settings libwgpu_native.so; do
    VERSION=1 run
    rm "$root/usr/lib/platelet/$app"
    run
    check "a missing $app is put back" grep -qE "^(program|library) 1$" "$root/usr/lib/platelet/$app"
    echo mine >> "$root/usr/lib/platelet/$app"
    was=$(sums)
    run
    check "a changed $app stops an update" ended 1
    check "a changed $app is named" says "/usr/lib/platelet/$app"
    check "a changed $app changes nothing else" [ "$(sums)" = "$was" ]
    rm "$root/usr/lib/platelet/$app"
done
run
check "all of the apps is back" [ "$before" = "$(all)" ]

# An installation from before there were apps.
was=$(sums)
for file in $(cd "$root" && find usr/lib/platelet/files usr/lib/platelet/settings usr/lib/platelet/libwgpu_native.so usr/share/applications usr/share/icons -type f); do
    rm "$root/$file"
    grep -v "  $file$" "$root/usr/lib/platelet/sums" > "$work/older"
    cat "$work/older" > "$root/usr/lib/platelet/sums"
done
check "the older set has no app" [ "$(wc -l < "$root/usr/lib/platelet/sums")" = 15 ]
run
check "an older installation gets the apps" [ "$was" = "$(sums)" ]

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
}

part_neighbours() {
for folder in usr usr/bin usr/lib usr/lib/systemd/user usr/share/licenses/platelet usr/lib/platelet usr/share/applications usr/share/icons/hicolor; do
    new neighbour; copy_set "$root" "$work/theirs"; root=$work/theirs; was=$(sums)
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
}

part_foreign() {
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
}

part_broken() {
new broken
for folder in usr/bin usr/lib/systemd/user usr/share/licenses/platelet usr/share/platelet/fonts usr/share/applications usr/share/icons/hicolor/scalable/apps usr/share/xdg-desktop-portal; do
    VERSION=$folder; export VERSION
    chmod u-w "$root/$folder"
    run
    chmod u+w "$root/$folder"
    if [ "$folder" = usr/bin ]; then check "a copy that fails says how to go on" says "Run ./install.sh again"; check "and ends with 1" ended 1; fi
    check "no part of a copy is left in $folder" [ "$before" = "$(all)" ]
    copy_set "$root" "$work/half"; root=$work/half
    run remove
    check "after a copy that failed in $folder everything can be removed" [ -z "$(all)" ]
    rm -rf "$root"; root=$work/broken
done
run
check "and installing again repairs it" [ "$got" = 0 ] && check "with the newest program" grep -q xdg-desktop-portal "$root/usr/bin/platelet"
}

part_words() {
(cd "$work" && DESTDIR=here "$repo/install.sh" > "$work/said" 2>&1)
check "a folder is meant from where the person is" [ -e "$work/here/usr/bin/platelet" ]
for words in wrong "remove now" --help put delete; do
    DESTDIR=$work/no "$repo/install.sh" $words > "$work/said" 2>&1; got=$?
    check "\`$words\` only shows how to use it" ended 2
done
DESTDIR= FAIL=1 "$repo/install.sh" > "$work/said" 2>&1
check "nobody is asked for a password before the build is done" no says "sudo was asked"
}

parts=${*:-plain rollback changed neighbours foreign broken words}
for part in $parts; do
    (
        trap - EXIT
        work=$base/$part
        mkdir "$work" || exit 1
        "part_$part" > "$base/$part.said" 2>&1
        [ "$?" != 127 ] || exit 1
        exit $failed
    ) &
    eval "pid_$part=$!"
done
for part in $parts; do
    eval "wait \$pid_$part" || { failed=1; echo "part $part:"; }
    cat "$base/$part.said"
done
exit $failed
