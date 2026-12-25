#!/bin/sh
# Explains the frames of a real trace with the real program, in words and in JSON.
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

blood build platelet.fixture.main --dev -o "$work/fixture"
blood build platelet.main --dev -o "$work/platelet"
cd "$work"
./fixture

# expect STATUS TEXT ARGS... runs `platelet explain ARGS` and looks for TEXT in what it says.
expect() {
    wanted=$1 text=$2
    shift 2
    status=0
    ./platelet explain "$@" > said 2>&1 || status=$?
    cat said
    test "$status" = "$wanted"
    grep -qF -- "$text" said
}

expect 0 'Frame 1 was shown on monitor 1' frame 1
expect 0 '"fate":"Shown"' frame 1 --json
expect 0 'Frame 3 was skipped' frame 3
expect 0 '"fate":{"Skipped":{"reason":"Refused"}}' frame 3 --json
expect 2 'Its frames are 1 to 4' frame 5
expect 2 '{"refused":{"NoFrame":{"frames":4}}}' frame 5 --json
expect 2 'usage: platelet explain' frame
expect 2 '{"refused":{"Trace":{"reason":"Usage"}}}' frame --json

mv session.platelet other.platelet
expect 2 "can't read session.platelet" frame 1
expect 0 'Frame 4 was shown on monitor 2' frame 4 --trace other.platelet
sed '$d' other.platelet > session.platelet
expect 2 'breaks off' frame 1
sed '1s/platelet\//unsupported\//' other.platelet > session.platelet
expect 2 '{"refused":{"Trace":{"reason":"Incompatible"}}}' frame 1 --json

# A trace that ends before the monitor answered.
sed '/"kind":"Flipped"/,$d' other.platelet > session.platelet
printf '{"count":%s,"end":"Stopped"}\n' "$(($(wc -l < session.platelet) - 1))" >> session.platelet
expect 0 'The trace ends before the monitor answered.' frame 1
expect 0 '"fate":"Unanswered"' frame 1 --json

# Monitors that answer late, a drawing that fails, and another terminal in between.
rm session.platelet
./fixture session.platelet trouble
expect 0 'The drawing failed' frame 4
expect 0 'Frame 4, the one before, was skipped.' frame 5
