#!/usr/bin/python3 -I
"""Runs inside the terminal and writes down what arrived: the folder, then every word of the command line."""
import os
import struct
import sys

assert os.isatty(0) and os.isatty(1)
assert os.readlink(f"/proc/{os.getppid()}/exe") in ("/usr/bin/wezterm-gui", "/usr/bin/foot", "/tmp/run/updated-foot")
with open("/proc/self/cmdline", "rb") as f:
    words = f.read().split(b"\0")[:-1]
# The interpreter and its option come from the first line of this file, or from the caller.
words = words[words.index(os.fsencode(sys.argv[0])) + 1 :]
# Exclusive, so that a second child fails the test.
with open(f"/tmp/run/record-{os.getpid()}", "xb") as f:
    for part in [os.getcwdb(), *words]:
        f.write(struct.pack("<I", len(part)) + part)
