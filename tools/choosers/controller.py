"""Asks the real portal frontend for files as apps do, and checks what comes back: controller.py FOLDER FILE_URI."""
import os, socket, subprocess, sys, time, traceback
from gi.repository import Gio, GLib

FOLDER, FILE = sys.argv[1:3]
ADDRESS = f"unix:path={FOLDER}/bus"
PORTAL = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop")
BACKEND = "org.freedesktop.impl.portal.desktop.platelet"
# Long enough for a loaded machine. A wait ends as soon as its condition holds.
PATIENCE = 15
# How long something that must not happen gets to happen.
QUIET = 0.4
CONFIRMED = (0, [FILE])
FAILED = (2, [])
programs = {}


def turn(until, what, patience=PATIENCE):
    context, end = GLib.MainContext.default(), time.monotonic() + patience
    while not until():
        if time.monotonic() > end:
            raise AssertionError(f"waited in vain: {what}")
        if not context.iteration(False):
            time.sleep(0.005)


def rest():
    end = time.monotonic() + QUIET
    turn(lambda: time.monotonic() > end, "quiet")


def host():
    try:
        with open(f"{FOLDER}/host.log") as log:
            return [line[6:].rstrip("\n").replace("Verdict.", "") for line in log if line.startswith("host: ")]
    except FileNotFoundError:
        return []


def shown(title):
    return [line.split()[1] for line in host() if line.startswith("show ") and line.endswith(f" title={title}")]


class App:
    """One connection to the bus, as an app has it."""

    def __init__(self):
        self.bus = Gio.DBusConnection.new_for_address_sync(
            ADDRESS, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION)
        self.count = 0

    def ask(self, title, parent=""):
        self.count += 1
        return Request(self, title, parent, f"t{self.count}")

    def has(self, name):
        return self.bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "NameHasOwner",
                                  GLib.Variant("(s)", (name,)), None, 0, 5000).unpack()[0]

    def ready(self):
        turn(lambda: self.has(PORTAL[0]) and self.has(BACKEND), "the frontend and the backend on the bus", 40)
        return self


class Request:
    def __init__(self, app, title, parent, token):
        self.app, self.title, self.answers = app, title, []
        self.path = f"{PORTAL[1]}/request/{app.bus.get_unique_name()[1:].replace('.', '_')}/{token}"
        app.bus.signal_subscribe(PORTAL[0], "org.freedesktop.portal.Request", "Response", self.path, None, 0, self.hear)
        handle = app.bus.call_sync(*PORTAL, "org.freedesktop.portal.FileChooser", "OpenFile", GLib.Variant(
            "(ssa{sv})", (parent, title, {"handle_token": GLib.Variant("s", token)})), None, 0, 5000)
        assert handle.unpack() == (self.path,)

    def hear(self, *news):
        code, results = news[5].unpack()
        self.answers.append((code, results.get("uris", [])))

    def close(self):
        self.app.bus.call_sync(PORTAL[0], self.path, "org.freedesktop.portal.Request", "Close", None, None, 0, 5000)

    def gets(self, answer):
        turn(lambda: self.answers, f"an answer to {self.title!r}")
        assert self.answers == [answer], (self.title, self.answers)

    def appears(self):
        turn(lambda: shown(self.title), f"{self.title!r} on the screen")
        assert len(shown(self.title)) == 1, host()

    def waits(self):
        assert not self.answers and not shown(self.title), (self.title, self.answers, host())


def window(name):
    path = f"{FOLDER}/{name}.window"
    turn(lambda: os.path.exists(path), f"the exports of window {name}")
    handles = open(path).read().split("\n")
    assert len(set(handles)) == 2
    return [f"wayland:{handle}" for handle in handles]


def confirm(app, title, parent=""):
    """A fresh request works, on its first try."""
    request = app.ask(f"confirm {title}", parent)
    request.gets(CONFIRMED)
    request.appears()


def start(name, *command):
    log = open(f"{FOLDER}/{name}.log", "a")
    programs[name] = subprocess.Popen(command, stdout=log, stderr=log)


def stop(name):
    programs[name].kill()
    programs[name].wait()


def start_bus():
    start("bus", "dbus-daemon", f"--config-file={FOLDER}/bus.conf", "--nofork", "--nopidfile")
    turn(lambda: os.path.exists(f"{FOLDER}/bus"), "the bus")


def start_frontend():
    start("frontend", "/usr/lib/xdg-desktop-portal")


def order():
    """One line for each real window, whatever names it goes by. The rest don't wait for each other."""
    app = App().ready()
    (a, again), (b, _) = window("A"), window("B")
    first = app.ask("wait first", a)
    first.appears()
    second = app.ask("confirm second", again)
    other, stranger, another = app.ask("confirm other", b), app.ask("confirm none"), app.ask("wait none")
    other.gets(CONFIRMED)
    stranger.gets(CONFIRMED)
    another.appears()
    rest()
    second.waits()
    assert not first.answers
    first.close()
    second.gets(CONFIRMED)
    another.close()
    turn(lambda: sum(line.startswith("late ") for line in host()) == 2, "both chooser windows gone")
    assert all(line.endswith(" Stale") for line in host() if line.startswith("late "))
    rest()
    assert not first.answers and not another.answers, "a closed request still answered"


def closed_in_line():
    app, (a, again) = App(), window("A")
    first = app.ask("wait ahead", a)
    first.appears()
    queued = app.ask("wait queued", again)
    queued.close()
    first.close()
    confirm(app, "after both", a)
    queued.waits()


def full():
    app, (a, again), (b, _) = App(), window("A"), window("B")
    line = [app.ask(f"wait place {i}", a if i % 2 else again) for i in range(8)]
    line[0].appears()
    app.ask("wait too many", a).gets(FAILED)
    confirm(app, "beside a full line", b)
    line[7].close()
    last = app.ask("confirm last", a)
    rest()
    last.waits()
    for request in line[:7]:
        request.close()
    last.gets(CONFIRMED)
    assert not any(request.answers for request in line)


def held():
    app, (a, _) = App(), window("A")
    app.ask("held key", a).gets(CONFIRMED)
    (one,) = shown("held key")
    assert [line for line in host() if line.startswith(f"answer {one} ")] == [f"answer {one} HeldInput", f"answer {one} Settled"]


def requester_exit():
    app, (a, _) = App(), window("A")
    child = os.path.abspath(__file__)
    process = subprocess.Popen([sys.executable, "-I", child, FOLDER, FILE, "ask", "wait orphan", a])
    turn(lambda: shown("wait orphan"), "the request of the app that dies")
    after = app.ask("confirm survivor", a)
    rest()
    after.waits()
    process.kill()
    process.wait()
    after.gets(CONFIRMED)
    assert f"dismiss {shown('wait orphan')[0]}" in host()


def window_gone():
    app, (b, _) = App(), window("B")
    first, second = app.ask("wait doomed", b), app.ask("confirm doomed", b)
    first.appears()
    open(f"{FOLDER}/B.close", "w").close()
    first.gets(FAILED)
    second.gets(FAILED)
    assert not shown(second.title)
    confirm(app, "for a name of nobody", b)


held_over = []


def before(what):
    app, (a, _) = App(), window("A")
    requests = [app.ask(f"wait {what}", a), app.ask(f"confirm in line, {what}", a), app.ask(f"wait alone, {what}")]
    requests[0].appears()
    requests[2].appears()
    held_over[:] = [app, requests]


def during(what):
    app, requests = held_over
    for request in requests:
        request.gets(FAILED)
    app.ask(f"confirm during {what}", window("A")[0]).gets(FAILED)
    app.ask(f"confirm alone during {what}").gets(FAILED)
    rest()
    assert not shown(requests[1].title) and not shown(f"confirm during {what}") and not shown(f"confirm alone during {what}")


def after(what):
    app, requests = held_over
    confirm(app, f"after {what}", window("A")[0])
    rest()
    assert all(request.answers == [FAILED] for request in requests)
    requests[1].answers.clear()
    requests[1].waits()


def crash():
    app, (a, _) = App(), window("A")
    ahead = app.ask("wait crash", a)
    ahead.appears()
    queued = app.ask("confirm lost with the shell", a)
    app.ask("crash now")
    ahead.gets(FAILED)
    queued.gets(FAILED)
    app.ready()
    confirm(app, "after the crash", a)
    queued.answers.clear()
    queued.waits()


def frontend():
    app, (a, _) = App(), window("A")
    first, queued = app.ask("wait old frontend", a), app.ask("confirm old frontend", a)
    first.appears()
    stop("frontend")
    turn(lambda: f"dismiss {shown(first.title)[0]}" in host(), "the end of what the old frontend asked")
    start_frontend()
    confirm(app.ready(), "new frontend", a)
    rest()
    assert not first.answers
    queued.waits()


def bus():
    app, (a, _) = App(), window("A")
    app.bus.set_exit_on_close(False)
    first, queued = app.ask("wait old bus", a), app.ask("confirm old bus", a)
    first.appears()
    stop("bus")
    turn(lambda: f"dismiss {shown(first.title)[0]}" in host(), "the end of what came over the old bus")
    stop("frontend")
    if os.path.exists(f"{FOLDER}/bus"):
        os.unlink(f"{FOLDER}/bus")
    start_bus()
    start_frontend()
    confirm(App().ready(), "new bus", a)
    rest()
    queued.waits()


STEPS = {step.__name__: step for step in (
    order, closed_in_line, full, held, requester_exit, window_gone, crash, frontend, bus)}
for case in ("lock", "suspend"):
    for step in (before, during, after):
        STEPS[f"{step.__name__}_{case}"] = lambda step=step, case=case: step(case)


def main():
    start_bus()
    start_frontend()
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(f"{FOLDER}/steps")
        listener.listen()
        while True:
            peer, _ = listener.accept()
            with peer:
                name = peer.recv(64).decode()
                try:
                    STEPS[name]()
                    print(f"passed {name}", flush=True)
                    peer.sendall(b"passed")
                except Exception:
                    print(f"FAILED {name}\n{traceback.format_exc()}", *host()[-12:], sep="\n", flush=True)
                    peer.sendall(b"failed")


if sys.argv[3:4] == ["ask"]:
    # An app of its own, for a test that kills it.
    App().ask(*sys.argv[4:])
    GLib.MainLoop().run()
else:
    main()
