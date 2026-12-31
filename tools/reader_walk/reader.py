"""A screen reader without a voice. It speaks AT-SPI by itself, through none of Platelet's code, and writes down what it hears."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

import dbus
import dbus.bus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

work = Path(sys.argv[1])
home = Path(os.environ["HOME"])
A = "org.a11y.atspi."
ROOT = "/org/a11y/atspi/accessible/root"
STATES = {1: "active", 4: "checked", 8: "enabled", 10: "expanded", 11: "focusable", 12: "focused", 16: "modal", 23: "selected", 25: "showing", 41: "checkable"}
heard, problems = [], []


def check(ok, what):
    if not ok:
        problems.append(what)


def shell_pids():
    out = []
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                words = (p / "cmdline").read_bytes().split(b"\0")
                if os.readlink(p / "exe") == os.path.realpath(work / "shell") and not any(w.startswith(b"--feed") for w in words):
                    out.append(int(p.name))
            except OSError:
                continue
    return sorted(out)


def usage(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    status = dict(line.split(":", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines() if ":" in line)
    return int(fields[11]) + int(fields[12]), int(status["voluntary_ctxt_switches"]), int(status["VmRSS"].split()[0])


def pump(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        while GLib.MainContext.default().iteration(False):
            pass
        time.sleep(0.005)


def until(so, seconds=6):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        pump(0.02)
        try:
            found = so()
        except dbus.DBusException:
            found = None
        if found:
            return found
    return None


def step(name):
    """Has the script do something, and waits until it did."""
    with (home / "ask").open("w") as f:
        f.write(name + "\n")
    with (home / "go").open() as f:
        f.read()
    pump(0.4)


class Control:
    def __init__(self, ref):
        self.who, self.path = str(ref[0]), str(ref[1])
        self.thing = bus.get_object(self.who, self.path, introspect=False)

    def call(self, interface, member, *args, signature=None):
        return self.thing.get_dbus_method(member, A + interface)(*args, signature=signature, timeout=3)

    def get(self, interface, name):
        return self.thing.Get(A + interface, name, dbus_interface="org.freedesktop.DBus.Properties", timeout=3)

    name = property(lambda c: str(c.get("Accessible", "Name")))
    about = property(lambda c: str(c.get("Accessible", "Description")))
    role = property(lambda c: str(c.call("Accessible", "GetRoleName")))
    offers = property(lambda c: [str(i).rsplit(".", 1)[1] for i in c.call("Accessible", "GetInterfaces")])
    place = property(lambda c: tuple(int(n) for n in c.call("Component", "GetExtents", dbus.UInt32(1), signature="u")))
    children = property(lambda c: [Control(r) for r in c.call("Accessible", "GetChildren")])

    @property
    def states(self):
        low, high = self.call("Accessible", "GetState")
        bits = int(low) | int(high) << 32
        return {name for n, name in STATES.items() if bits >> n & 1}

    def press(self):
        return bool(self.call("Action", "DoAction", dbus.Int32(0), signature="i"))

    def walk(self, depth=0):
        yield depth, self
        for c in self.children:
            yield from c.walk(depth + 1)


def program():
    apps = Control(("org.a11y.atspi.Registry", ROOT)).children
    return next((a for a in apps if a.name == "Platelet"), None)


def find(role, name, inside=None):
    for _, c in (inside or program()).walk():
        if c.role == role and c.name == name:
            return c
    return None


def focused():
    return next((c for _, c in program().walk() if c.path != ROOT and "focused" in c.states), None)


def on_event(*args, member=None, path=None, interface=None, sender=None):
    if not (interface or "").startswith(A + "Event.") or len(args) < 4:
        return
    detail, first, value = str(args[0]), int(args[1]), args[3]
    line = f"{member} {detail} {first} {value if isinstance(value, str) else ''}".strip()
    if member == "StateChanged" and detail == "focused" and first:
        try:
            c = Control((sender, path))
            line += f"  -> {c.name}, {c.role}" + (f", {c.about}" if c.about else "")
        except dbus.DBusException:
            line += "  -> gone"
    heard.append(line)


def main():
    global bus
    pump(1.5)
    pid = shell_pids()[0]
    before = usage(pid)
    pump(4)
    after = usage(pid)
    alone = (after[0] - before[0], after[1] - before[1], after[2])
    session = dbus.bus.BusConnection(f"unix:path={work}/bus")
    status = session.get_object("org.a11y.Bus", "/org/a11y/bus", introspect=False)
    switch = lambda on: status.Set("org.a11y.Status", "IsEnabled", dbus.Boolean(on, variant_level=1), dbus_interface="org.freedesktop.DBus.Properties")
    bus = dbus.bus.BusConnection(str(status.GetAddress(dbus_interface="org.a11y.Bus")))
    pump(0.7)
    check(until(program, 1) is None, "the shell is on the accessibility bus although no reader is on")
    switch(True)
    app = until(program)
    check(app is not None, "the shell never came to the accessibility bus")
    if app is None:
        return
    bus.add_signal_receiver(on_event, member_keyword="member", path_keyword="path", interface_keyword="interface", sender_keyword="sender")
    registry = bus.get_object("org.a11y.atspi.Registry", "/org/a11y/atspi/registry", introspect=False)
    for kind in ("object:", "window:"):
        registry.RegisterEvent(kind, dbus.Array([], signature="s"), "", dbus_interface=A + "Registry")
    # A second reader that hangs from here on. It must not hold anyone up.
    stuck = subprocess.Popen(["/usr/bin/dbus-monitor", "--address", str(status.GetAddress(dbus_interface="org.a11y.Bus")), "type='signal'"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pump(0.5)
    stuck.send_signal(signal.SIGSTOP)
    before = usage(pid)
    pump(4)
    after = usage(pid)
    listening = (after[0] - before[0], after[1] - before[1], after[2])

    walk = []

    def note(title):
        walk.append(f"== {title}")
        for depth, c in program().walk():
            if c.path == ROOT:
                continue
            states = sorted(c.states - {"enabled", "showing", "focusable"})
            walk.append("  " * depth + f"{c.role} \"{c.name}\"" + (f" ({c.about})" if c.about else "") + f" {c.place} {' '.join(states)} [{' '.join(c.offers[2:])}]")
            check(c.name or c.role in ("panel", "list"), f"{title}: a {c.role} has no name")
            check(c.role == "frame" or c.role == "dialog" or c.place[2] > 0 and c.place[3] > 0, f"{title}: {c.name} is nowhere")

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
    check(any("Announcement" in line and "Harbor" in line and "2 results" in line for line in heard), "nobody said what was found")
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
    os.kill(pid, signal.SIGKILL)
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


DBusGMainLoop(set_as_default=True)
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
