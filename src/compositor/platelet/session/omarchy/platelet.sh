# Omarchy's login screen has no list of sessions. This has it find Platelet's `quickshell`, which adds one.
if [ "${USER:-}" = greeter ]; then PATH=/usr/lib/platelet/omarchy:$PATH; fi
