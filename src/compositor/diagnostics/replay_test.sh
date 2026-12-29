#!/bin/sh
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

if [ "$#" = 1 ]; then cp "$1" "$work/diagnostics"; else blood build diagnostics.main --dev -o "$work/diagnostics"; fi
cd "$work"
for schedule in start desktop monitors trouble; do
    for name in first second; do
        rm -f "$name.platelet"
        ./diagnostics record fixture "$schedule" --trace "$name.platelet"
        ./diagnostics replay "$name.platelet" --json > "$name.json"
    done
    cmp first.platelet second.platelet
    cmp first.json second.json
    grep -q Exact first.json
    ./diagnostics replay first.platelet
done
rm -f first.platelet
./diagnostics record fixture --trace first.platelet

expect() {
    status=0
    ./diagnostics replay changed.platelet --json > result.json || status=$?
    cat result.json
    test "$status" = "$1"
    grep -q "$2" result.json
}

sed '/"kind":"Reply"/ {
    s/"object":2,"value":0/"object":1,"value":2/
    t
    s/"object":1,"value":2/"object":2,"value":0/
}' first.platelet > changed.platelet
expect 1 Different
grep -q '"turn":3' result.json
sed '$d' first.platelet > changed.platelet
expect 2 Incomplete
sed '1s/platelet\//unsupported\//' first.platelet > changed.platelet
expect 2 Incompatible
