#!/bin/sh
# Exercise the installed unit's hooks without starting a user manager or touching a session.
set -eu
unit=$(dirname "$0")/platelet.service
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/usr/bin" "$root/usr/lib/platelet" "$root/runtime/platelet"
program=$root/usr/bin/platelet
release() {
    printf '#!/bin/sh\n[ "$*" = "login --verify-installed" ] && exit 0\necho "%s $*"\n' "$1" > "$program.new"
    chmod 755 "$program.new"
    mv -fT "$program.new" "$program"
    for helper in shell auth; do
        path=$root/usr/lib/platelet/$helper
        cp "$program" "$path.new"
        mv -fT "$path.new" "$path"
    done
}
hook() {
    sed -n "s|^$1=||p" "$unit" | sed "s|/usr/bin/platelet|$program|g; s|/usr/lib/platelet|$root/usr/lib/platelet|g; s|%t|$root/runtime|g" > "$root/hook"
    sh -e "$root/hook"
}
# Replace the installation after setup, before the service manager starts the desktop.
release v1
hook ExecStartPre
release v2
started=$(XDG_SESSION_ID=42 hook ExecStart)
stopped=$(SERVICE_RESULT=exit-code hook ExecStopPost)
if [ "$started" != 'v1 --session 42' ] || [ "$stopped" != 'v1 login --cleanup' ]; then
    echo "between hooks: $started; $stopped" >&2
    exit 1
fi
for helper in shell auth; do
    [ "$("$root/runtime/platelet/programs/$helper" retry)" = 'v1 retry' ]
done

for result in success exit-code signal; do
    release v1
    hook ExecStartPre
    [ "$(stat -c %a "$root/runtime/platelet/programs/platelet")" = 700 ]
    [ "$(XDG_SESSION_ID=42 hook ExecStart)" = 'v1 --session 42' ]
    release v2
    actual=$(SERVICE_RESULT=$result hook ExecStopPost)
    if [ "$actual" != 'v1 login --cleanup' ]; then
        echo "$result ran '$actual', expected v1 login --cleanup" >&2
        exit 1
    fi
    hook ExecStartPre
    [ "$(XDG_SESSION_ID=43 hook ExecStart)" = 'v2 --session 43' ]
    [ "$(hook ExecStopPost)" = 'v2 login --cleanup' ]
done

# Failure at the last copy cannot publish the earlier copies or run stale cleanup.
rm "$root/usr/lib/platelet/auth"
if hook ExecStartPre 2>/dev/null; then exit 1; fi
[ ! -e "$root/runtime/platelet/programs" ] && [ ! -e "$root/runtime/platelet/programs.new" ] || exit 1
if hook ExecStopPost 2>/dev/null; then exit 1; fi
release v3
hook ExecStartPre
[ "$(XDG_SESSION_ID=44 hook ExecStart)" = 'v3 --session 44' ]
[ "$(SERVICE_RESULT=exit-code hook ExecStopPost)" = 'v3 login --cleanup' ]

# A verifier failure must stop before any new executable can be published.
printf '#!/bin/sh\nexit 1\n' > "$program"
if hook ExecStartPre 2>/dev/null; then exit 1; fi
[ ! -e "$root/runtime/platelet/programs" ] && [ ! -e "$root/runtime/platelet/programs.new" ] || exit 1
