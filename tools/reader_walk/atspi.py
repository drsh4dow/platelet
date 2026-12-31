"""A screen reader without a voice. It speaks AT-SPI by itself, through none of Platelet's code, and writes down what it hears."""
import time

import dbus
import dbus.bus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

DBusGMainLoop(set_as_default=True)
A = "org.a11y.atspi."
ROOT = "/org/a11y/atspi/accessible/root"
STATES = {1: "active", 4: "checked", 8: "enabled", 10: "expanded", 11: "focusable", 12: "focused", 16: "modal", 23: "selected", 25: "showing", 41: "checkable"}
heard, problems, walk = [], [], []
dead = set()
bus = None


def check(ok, what):
    if not ok:
        problems.append(what)


def pump(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        while GLib.MainContext.default().iteration(False):
            pass
        time.sleep(0.005)


def outside(work, what):
    """Asks outside.py, which sees the processes."""
    (work / "ask.new").write_text(what)
    (work / "ask.new").rename(work / "ask-outside")
    answer = work / "answer-outside"
    end = time.monotonic() + 3
    while not answer.exists() and time.monotonic() < end:
        time.sleep(0.01)
    text = answer.read_text()
    answer.unlink()
    return tuple(int(n) for n in text.split())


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

    def act(self, name):
        """The action called so, or False."""
        names = [str(a[0]) for a in self.call("Action", "GetActions")] if "Action" in self.offers else []
        return name in names and bool(self.call("Action", "DoAction", dbus.Int32(names.index(name)), signature="i"))

    value = property(lambda c: float(c.get("Value", "CurrentValue")), lambda c, to: c.thing.Set(A + "Value", "CurrentValue", dbus.Double(to, variant_level=1), dbus_interface="org.freedesktop.DBus.Properties", timeout=3))

    def walk(self, depth=0):
        yield depth, self
        for c in self.children:
            yield from c.walk(depth + 1)


def program(name="Platelet"):
    apps = [a for a in Control(("org.a11y.atspi.Registry", ROOT)).children]
    check(len({a.who for a in apps}) == len(apps), "a program is there twice")
    return next((a for a in apps if a.name == name), None)


def find(role, name, inside=None, app="Platelet"):
    for _, c in (inside or program(app)).walk():
        if c.role == role and c.name == name:
            return c
    return None


def focused(app="Platelet"):
    return next((c for _, c in program(app).walk() if c.path != ROOT and "focused" in c.states), None)


def on_event(*args, member=None, path=None, interface=None, sender=None):
    if not (interface or "").startswith(A + "Event.") or len(args) < 4:
        return
    detail, first, value = str(args[0]), int(args[1]), args[3]
    # Readers such as Orca go on thinking that a dead one is dead.
    check((sender, path) not in dead, f"{path} is dead and says {member} {detail}")
    if member == "StateChanged" and detail == "defunct" and first:
        dead.add((sender, path))
    line = f"{member} {detail} {first} {value if isinstance(value, str) else ''}".strip()
    if member == "StateChanged" and detail == "focused" and first:
        try:
            c = Control((sender, path))
            line += f"  -> {c.name}, {c.role}" + (f", {c.about}" if c.about else "")
        except dbus.DBusException:
            line += "  -> gone"
    heard.append(line)


def note(title, app="Platelet"):
    """Writes down everything that is told, and what is wrong with it."""
    walk.append(f"== {title}")
    for depth, c in program(app).walk():
        if c.path == ROOT:
            continue
        states = sorted(c.states - {"enabled", "showing", "focusable"})
        walk.append("  " * depth + f"{c.role} \"{c.name}\"" + (f" ({c.about})" if c.about else "") + f" {c.place} {' '.join(states)} [{' '.join(c.offers[2:])}]")
        check(c.name or c.role in ("panel", "list", "table"), f"{title}: a {c.role} has no name")
        check(c.role in ("frame", "dialog") or c.place[2] > 0 and c.place[3] > 0, f"{title}: {c.name} is nowhere")


def turn_on(address):
    """The switch, the accessibility bus and all its events."""
    global bus
    status = dbus.bus.BusConnection(address).get_object("org.a11y.Bus", "/org/a11y/bus", introspect=False)
    where = str(status.GetAddress(dbus_interface="org.a11y.Bus"))
    bus = dbus.bus.BusConnection(where)
    return where, lambda on: status.Set("org.a11y.Status", "IsEnabled", dbus.Boolean(on, variant_level=1), dbus_interface="org.freedesktop.DBus.Properties")


def listen():
    bus.add_signal_receiver(on_event, member_keyword="member", path_keyword="path", interface_keyword="interface", sender_keyword="sender")
    registry = bus.get_object("org.a11y.atspi.Registry", "/org/a11y/atspi/registry", introspect=False)
    for kind in ("object:", "window:"):
        registry.RegisterEvent(kind, dbus.Array([], signature="s"), "", dbus_interface=A + "Registry")
