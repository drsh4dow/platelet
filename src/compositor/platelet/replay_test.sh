#!/bin/sh
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

blood build platelet.fixture.main --dev -o "$work/fixture"
blood build platelet.main --dev -o "$work/platelet"
cd "$work"
for schedule in start desktop monitors trouble; do
    for name in first second; do
        rm -f "$name.platelet"
        ./fixture "$name.platelet" "$schedule"
        ./platelet replay "$name.platelet" --json > "$name.json"
    done
    cmp first.platelet second.platelet
    cmp first.json second.json
    grep -q Exact first.json
    ./platelet replay first.platelet
done
rm -f first.platelet
./fixture first.platelet

expect() {
    status=0
    ./platelet replay changed.platelet --json > result.json || status=$?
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
