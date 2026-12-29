#!/bin/sh
# Exercise the installed unit's hooks without starting a user manager or touching a session.
set -eu
unit=$(dirname "$0")/platelet.service
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/usr/bin" "$root/usr/lib/platelet" "$root/runtime/platelet"
program=$root/usr/bin/platelet
release() {
    printf '#!/bin/sh\necho "%s $*"\n' "$1" > "$program.new"
    chmod 755 "$program.new"
    mv -fT "$program.new" "$program"
}
hook() {
    sed -n "s|^$1=||p" "$unit" | sed "s|/usr/bin/platelet|$program|g; s|/usr/lib/platelet|$root/usr/lib/platelet|g; s|%t|$root/runtime|g" > "$root/hook"
    sh -e "$root/hook"
}
for result in success exit-code signal; do
    release v1
    hook ExecStartPre
    [ "$(stat -c %a "$root/runtime/platelet/cleanup")" = 700 ]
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

# A failed preparation must never leave the previous invocation executable.
rm "$program"
if hook ExecStartPre 2>/dev/null; then exit 1; fi
[ ! -e "$root/runtime/platelet/cleanup" ]
