"""Runs beside the desktop, where its processes can be seen: says what a program costs, or ends it, when the reader asks by a file."""
import os
from pathlib import Path
import signal
import sys
import time

work = Path(sys.argv[1])


def pid(name):
    program = os.fsencode(os.path.realpath(name))
    for p in sorted((int(p.name) for p in Path("/proc").iterdir() if p.name.isdigit()), reverse=True):
        try:
            words = Path(f"/proc/{p}/cmdline").read_bytes().split(b"\0")
            parent = int(Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()[1])
            above = Path(f"/proc/{parent}/cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        if words[0] in (program, os.fsencode(name)) and above[0] != words[0]:
            return p


def usage(name):
    p = pid(name)
    fields = Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()
    status = dict(line.split(":", 1) for line in Path(f"/proc/{p}/status").read_text().splitlines() if ":" in line)
    return f"{int(fields[11]) + int(fields[12])} {int(status['voluntary_ctxt_switches'])} {int(status['VmRSS'].split()[0])}"


while True:
    ask = work / "ask-outside"
    if ask.exists():
        # What to do, and to which program by its path. Without one it is the shell beside this file.
        what, _, name = ask.read_text().partition(" ")
        name = Path(name) if name else work / "shell"
        ask.unlink()
        try:
            if what == "kill":
                os.kill(pid(name), signal.SIGKILL)
                answer = "0 0 0"
            else:
                answer = usage(name)
        except (OSError, TypeError) as error:
            answer = f"cannot: {error}"
        (work / "answer.new").write_text(answer)
        (work / "answer.new").rename(work / "answer-outside")
    time.sleep(0.02)
