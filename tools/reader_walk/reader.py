"""The walk through the shell for tools/screen-reader."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import dbus

sys.path.insert(0, str(Path(__file__).parent))
import atspi
from atspi import A, check, find, focused, heard, listen, note, problems, program, pump, turn_on, until, walk

work = Path(sys.argv[1])
home = Path(os.environ["HOME"])


def outside(what):
    """Asks outside.py, which sees the shell's process."""
    (work / "ask.new").write_text(what)
    (work / "ask.new").rename(work / "ask-outside")
    answer = work / "answer-outside"
    end = time.monotonic() + 3
    while not answer.exists() and time.monotonic() < end:
        time.sleep(0.01)
    text = answer.read_text()
    answer.unlink()
    return tuple(int(n) for n in text.split())


def step(name):
    """Has the script do something, and waits until it did."""
    with (home / "ask").open("w") as f:
        f.write(name + "\n")
    with (home / "go").open() as f:
        f.read()
    pump(0.4)


def main():
    pump(1.5)
    before = outside("usage")
    pump(4)
    after = outside("usage")
    alone = (after[0] - before[0], after[1] - before[1], after[2])
    where, switch = turn_on(f"unix:path={work}/bus")
    pump(0.7)
    check(until(program, 1) is None, "the shell is on the accessibility bus although no reader is on")
    switch(True)
    app = until(program)
    check(app is not None, "the shell never came to the accessibility bus")
    if app is None:
        return
    listen()
    # A second reader that hangs from here on. It must not hold anyone up.
    stuck = subprocess.Popen(["/usr/bin/dbus-monitor", "--address", where, "type='signal'"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pump(0.5)
    stuck.send_signal(signal.SIGSTOP)
    before = outside("usage")
    pump(4)
    after = outside("usage")
    listening = (after[0] - before[0], after[1] - before[1], after[2])

    note("bar")
    power = find("button", "Power")
    check(power is not None and "expanded" not in power.states, "the bar has no closed Power button")
    check(power.press(), "Power can't be pressed")
    check(until(lambda: find("menu item", "Lock")) is not None, "a press on Power opened no menu")
    note("power menu")
    check("expanded" in power.states, "Power doesn't say that it is open")
    # Where it says a control is, that control is found.
    x, y, w, h = power.place
    bar = next(c for c in program().children if c.name == "Bar")
    hit = bar.call("Component", "GetAccessibleAtPoint", dbus.Int32(x + w // 2), dbus.Int32(y + h // 2), dbus.UInt32(1), signature="iiu")
    check(str(hit[1]) == power.path, "another control is where Power says it is")
    power.press()
    check(until(lambda: find("menu item", "Lock") is None), "a second press didn't close the menu")

    heard.append("-- the person opens the launcher")
    step("launcher")
    f = focused()
    check(f is not None and (f.role, f.name) == ("entry", "Search"), f"the launcher's search has no focus but {f and f.name}")
    heard.append("-- types har")
    step("letters")
    note("launcher")
    check(str(focused().call("Text", "GetText", dbus.Int32(0), dbus.Int32(-1), signature="ii")) == "har", "the search doesn't say har")
    check(any("Announcement" in line and "Harbor" in line and "results" in line for line in heard), "nobody said what was found")
    heard.append("-- presses Down")
    step("down")
    f = focused()
    check(f is not None and f.role == "list item" and f.name.startswith("Harbor"), f"Down doesn't go to a result but to {f and f.name}")
    heard.append("-- presses Escape")
    step("escape")
    check(find("entry", "Search") is None, "a closed launcher is still told")

    heard.append("-- locks the screen and types three letters")
    at_lock = len(heard)
    step("lock")
    note("locked")
    names = [c.name for c in program().children]
    check(names == ["Locked"], f"locked, these are told: {names}")
    f = focused()
    check(f is not None and f.role == "password text" and str(f.call("Text", "GetText", dbus.Int32(0), dbus.Int32(-1), signature="ii")) == "•••", "the lock doesn't tell of three letters")
    heard.append("-- presses Enter")
    step("wrong")
    check(until(lambda: any("Wrong password" in line for line in heard[at_lock:]), 5), "nobody said that the password was wrong")
    check(not any(word in line for line in heard[at_lock:] for word in ("TextChanged insert 0 s", "sec")), "letters of the password were told")
    heard.append("-- types the right password")
    step("unlock")
    check(until(lambda: find("button", "Power")) is not None, "after the lock the bar is not told")

    heard.append("-- the shell dies")
    outside("kill")
    old = app.who
    back = until(lambda: (lambda p: p if p and p.who != old else None)(program()), 12)
    check(back is not None and until(lambda: find("button", "Power")) is not None, "a new shell is not told")
    heard.append("-- the reader is switched off")
    switch(False)
    check(until(lambda: program() is None), "the shell stays on the accessibility bus without a reader")
    stuck.kill()
    (work / "walk.txt").write_text("\n".join(walk) + "\n")
    (work / "costs.txt").write_text(f"4 s at rest, no reader: {alone[0]} ticks, {alone[1]} wakeups, {alone[2]} kB\n4 s at rest, a reader and one that hangs: {listening[0]} ticks, {listening[1]} wakeups, {listening[2]} kB\n")
    check(alone[1] <= 2, f"without a reader the shell woke {alone[1]} times in 4 s")


# The script's `start` waits for this program to join the display.
wayland = socket.socket(socket.AF_UNIX)
wayland.connect(str(home / os.environ["WAYLAND_DISPLAY"]))
try:
    main()
except Exception as error:  # noqa: BLE001  whatever it is belongs in the verdict
    problems.append(f"{type(error).__name__}: {error} at line {error.__traceback__.tb_next.tb_lineno if error.__traceback__.tb_next else '?'}")
(work / "heard.txt").write_text("\n".join(heard) + "\n")
(work / "verdict").write_text("".join(p + "\n" for p in problems) or "passed\n")
try:
    fd = os.open(home / "ask", os.O_WRONLY | os.O_NONBLOCK)
    os.write(fd, b"done\n")
except OSError:
    pass
time.sleep(1)
