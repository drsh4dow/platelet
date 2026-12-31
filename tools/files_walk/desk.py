"""Stands beside the desktop in tools/test-files-walk: the user's systemd, and the eyes of the script.

Starts what the desktop's own launcher asks for. Answers one question of the script at a time. What a window is comes
from the desktop's query socket. Who got a key, and what an app committed, comes from that app's own Wayland log.
"""
import json, os, re, signal, socket, subprocess, sys, threading, time
from pathlib import Path
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

home, out = Path("/tmp/run"), Path("/tmp/out")
LINE = re.compile(r"^\[ *(\d+)\.(\d+)\] +(?:\{[^}]*\} +)?(?:discarded )?(-> )?([a-z_0-9]+)[@#](\d+)\.([a-z_0-9]+)\((.*)\)$")
WRAP = 2 ** 32 / 1e6


class Wrong(Exception):
    pass


class App:
    """One program that the launcher started, and everything that its log says."""

    def __init__(self, words, child, log):
        self.words, self.child, self.log = words, child, log
        self.at, self.rest = 0, ""
        self.keys, self.commits, self.shown, self.entered = [], [], [], False
        self.asked, self.pending, self.root = None, {}, None

    def read(self):
        with open(self.log, errors="replace") as f:
            f.seek(self.at)
            text = self.rest + f.read()
            self.at = f.tell()
        lines = text.split("\n")
        self.rest = lines.pop()
        now = time.time()
        for line in lines:
            m = LINE.match(line)
            if not m:
                continue
            ms, us, sent, kind, number, what, args = m.groups()
            # The log has the lower 32 bits of the microseconds.
            t = int(ms) / 1e3 + int(us) / 1e6
            t += round((now - t) / WRAP) * WRAP
            self.hear(t, bool(sent), kind, number, what, args)

    def hear(self, t, sent, kind, number, what, args):
        if kind == "wl_keyboard" and what == "key":
            _, _, key, state = [a.strip() for a in args.split(",")]
            self.keys.append((t, int(key), int(state)))
        elif kind == "wl_keyboard" and what in ("enter", "leave"):
            self.entered = what == "enter"
        elif kind == "xdg_wm_base" and what == "get_xdg_surface" and self.root is None:
            self.root = re.search(r"wl_surface[@#](\d+)", args)[1]
        elif kind == "xdg_toplevel" and what == "configure":
            w, h = args.split(",")[:2]
            self.pending["asked"] = (int(w), int(h))
        elif kind == "xdg_surface" and what == "ack_configure":
            self.asked = self.pending.pop("asked", self.asked)
            self.pending["acked"] = self.asked
        elif kind == "wl_surface" and number == self.root and sent:
            if what == "frame":
                self.pending["frame"] = re.search(r"wl_callback[@#](\d+)", args)[1]
            elif what == "commit":
                self.commits.append((t, self.pending.pop("acked", None), self.pending.pop("frame", None)))
        elif kind == "wl_callback" and what == "done":
            self.shown.append((t, number))


class Desk:
    def __init__(self):
        self.apps, self.names, self.ids, self.kept = [], {}, {}, {}
        self.mark, self.step, self.steps, self.last = time.time(), "", [], None
        self.jobs = 0

    # ---- the user's systemd

    def call(self, conn, sender, path, interface, method, params, ask):
        if method == "Subscribe":
            ask.return_value(None)
            return
        unit, _, properties, _ = params.unpack()
        properties = dict(properties)
        assert properties["Type"] == "exec", properties["Type"]
        [(_, words, _)] = properties["ExecStartEx"]
        env = {"PATH": "/usr/bin", "HOME": "/home/walk", "XDG_RUNTIME_DIR": str(self.folder()), "XDG_DATA_DIRS": os.environ["XDG_DATA_DIRS"],
               "XDG_CACHE_HOME": "/tmp/cache", "LANG": "C.UTF-8", "LIBGL_ALWAYS_SOFTWARE": "1",
               "PLATELET_FONTS": "/tmp/fonts", "VK_DRIVER_FILES": os.environ["VK_DRIVER_FILES"]}
        env.update(v.split("=", 1) for v in properties.get("Environment", []))
        env.update(SHELL="/tmp/source/terminal", WAYLAND_DEBUG="client", TYPED=f"/tmp/run/typed.{len(self.apps)}")
        folder = properties.get("WorkingDirectory") or env["HOME"]
        checks = [check for _, check, _ in properties.get("ExecStartPreEx", [])]
        well = all(subprocess.run(check, env=env, cwd=folder, capture_output=True).returncode == 0 for check in checks)
        log = out / f"app-{len(self.apps)}.log"
        if well:
            child = subprocess.Popen(words, env=env, cwd=folder, stdout=subprocess.DEVNULL, stderr=open(log, "w"), start_new_session=True)
            self.apps.append(App(words, child, log))
        self.jobs += 1
        ask.return_value(GLib.Variant("(o)", (f"/job/{self.jobs}",)))
        news = GLib.Variant("(uoss)", (self.jobs, f"/job/{self.jobs}", unit, "done" if well else "failed"))
        conn.emit_signal(sender, "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager", "JobRemoved", news)

    def serve(self):
        xml = """<node><interface name="org.freedesktop.systemd1.Manager"><method name="Subscribe"/><method name="StartTransientUnit">
            <arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a(sv)" direction="in"/><arg type="a(sa(sv))" direction="in"/>
            <arg type="o" direction="out"/></method></interface></node>"""
        kind = Gio.DBusConnectionFlags
        conn = Gio.DBusConnection.new_for_address_sync(f"unix:path={home}/bus", kind.AUTHENTICATION_CLIENT | kind.MESSAGE_BUS_CONNECTION, None, None)
        conn.register_object("/org/freedesktop/systemd1", Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0], self.call, None, None)
        conn.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName",
                       GLib.Variant("(su)", ("org.freedesktop.systemd1", 4)), None, 0, 2000, None)

    # ---- what the desktop says

    def folder(self):
        return next(home.glob("platelet-headless-*"))

    def look(self):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(5)
            s.connect(str(next(self.folder().glob("wayland-*.platelet"))))
            until = time.clock_gettime_ns(time.CLOCK_MONOTONIC) + 2_000_000_000
            s.sendall((json.dumps({"version": 1, "id": 1, "until_ns": until, "ask": {"kind": "query", "list": "all"}}) + "\n").encode())
            text = b""
            while not text.endswith(b"\n"):
                more = s.recv(65536)
                if not more:
                    raise Wrong(f"half an answer: {text[-200:]}")
                text += more
        reply = json.loads(text)
        if not reply["ok"]:
            raise Wrong(f"the desktop refused: {reply['problem']}")
        for app in self.apps:
            app.read()
        return reply["snapshot"]

    def window(self, name, look):
        found = [w for w in look["windows"] if (w["id"], w["generation"]) == self.ids[name]]
        if not found:
            raise Wrong(f"{name} has no window any more")
        return found[0]

    def until(self, check, limit=8.0):
        """Asks again until it holds. The first answer after the limit says what is wrong."""
        end = time.monotonic() + limit
        while True:
            try:
                return check()
            except Wrong:
                if time.monotonic() > end:
                    raise
                time.sleep(0.02)

    # ---- the questions of the script

    def do_step(self, *words):
        self.step, self.mark = " ".join(words), time.time()
        self.steps.append({"step": self.step, "began": self.mark})

    def do_now(self):
        """Right before an input: what comes after this moment comes from it."""
        self.mark = time.time()

    def do_took(self, what):
        self.steps[-1][what] = round((time.time() - self.mark) * 1000)

    def do_window(self, name, app):
        """The newest window is `name` from now on, and belongs to the program that was started last."""
        def new():
            fresh = [w for w in self.look()["windows"] if (w["id"], w["generation"]) not in self.ids.values()]
            if len(fresh) != 1 or fresh[0]["app"] != app:
                raise Wrong(f"new windows: {[w['app'] for w in fresh]}, wanted one of {app}")
            return fresh[0]
        w = self.until(new, 20)
        self.ids[name], self.names[name] = (w["id"], w["generation"]), self.apps[-1]

    def do_starts(self, count):
        if len(self.apps) != int(count):
            raise Wrong(f"{len(self.apps)} programs were started: {[a.words for a in self.apps]}")

    def do_place(self, name, *facts):
        """Placement, workspace number, connector and area, each `-` if it does not matter. An area may be off by a pixel."""
        def holds():
            look = self.look()
            w = self.window(name, look)
            place = "minimized" if w["minimized"] else "floating" if w["floating"] else "tiled"
            connector = next((m["connector"] for m in look["monitors"] if m["output"] == w["output"]), "nowhere")
            now = [place, str(w["workspace"]), connector, *(w[k] for k in "xywh")]
            for i, (is_, wanted) in enumerate(zip(now, facts)):
                if wanted != "-" and (abs(is_ - int(wanted)) > 1 if i > 2 else is_ != wanted):
                    raise Wrong(f"{name} is {' '.join(map(str, now))}, wanted {' '.join(facts)}")
        self.until(holds)

    def do_title(self, name, *words):
        def holds():
            w = self.window(name, self.look())
            if w["title"] != " ".join(words):
                raise Wrong(f"{name} says {w['title']!r}")
        self.until(holds)

    def do_focus(self, name):
        """The desktop and the app itself have to agree, and no other app may think that it has the keyboard."""
        def holds():
            look = self.look()
            focused = [n for n, i in self.ids.items() if any((w["id"], w["generation"]) == i and w["focused"] for w in look["windows"])]
            entered = [n for n, a in self.names.items() if a.entered and a.child.poll() is None]
            wanted = [] if name == "nobody" else [name]
            if focused != wanted or entered != wanted:
                raise Wrong(f"the desktop says {focused}, the apps say {entered}, wanted {wanted}")
        self.until(holds)

    def do_hears(self, name, *codes):
        """Since the last `now` or `step`, exactly these keys came to this app, down and up, and none to any other."""
        wanted = [(int(c), s) for c in codes for s in (1, 0)]
        def holds():
            self.look()
            got = {n: [(k, s) for t, k, s in a.keys if t >= self.mark] for n, a in self.names.items()}
            if got != {n: wanted if n == name else [] for n in got}:
                raise Wrong(f"keys came to {got}, wanted {wanted} for {name}")
        if name == "nobody":
            # Nothing announces that a key will never come.
            time.sleep(0.3)
            return holds()
        self.until(holds)

    def do_keep(self, name, what):
        """Remembers which workspace this window is on, by its lifetime."""
        self.kept[what] = self.window(name, self.look())["home_id"]

    def do_kept(self, name, what, number, home):
        """The same workspace lifetime as remembered, now with this number, as a guest of `home` or `-`."""
        def holds():
            look = self.look()
            w = self.window(name, look)
            [space] = [s for s in look["workspaces"] if s["home_id"] == w["home_id"]]
            now, wanted = (w["home_id"], space["number"], space["guest_of"] or "-"), (self.kept[what], int(number), home)
            if now != wanted:
                raise Wrong(f"{name} is on workspace {now}, wanted {wanted}")
        self.until(holds)

    def do_left(self, name, what):
        if self.window(name, self.look())["home_id"] == self.kept[what]:
            raise Wrong(f"{name} is still on that workspace")

    def do_shows(self, connector, number):
        def holds():
            look = self.look()
            outputs = [m["output"] for m in look["monitors"] if m["connector"] == connector]
            now = [s["number"] for s in look["workspaces"] if s["output"] in outputs and s["shown"]]
            if now != [int(number)]:
                raise Wrong(f"{connector} shows {now}, wanted {number}")
        self.until(holds)

    def do_committed(self, name, w, h):
        """Since the last mark the app committed a picture for that size. Notes how long that took."""
        app = self.names[name]
        def holds():
            self.look()
            sizes = [c for c in app.commits if c[0] >= self.mark and c[1]]
            fit = [c for c in sizes if abs(c[1][0] - int(w)) <= 1 and abs(c[1][1] - int(h)) <= 1]
            if not fit:
                raise Wrong(f"{name} committed {[c[1] for c in sizes]} since then, wanted {w}x{h}")
            return fit[0]
        t, _, frame = self.until(holds)
        self.last = (app, t, frame)
        self.steps[-1]["committed"] = round((t - self.mark) * 1000)

    def do_uncommitted(self, name):
        self.look()
        since = [c[1] for c in self.names[name].commits if c[0] >= self.mark]
        if since:
            raise Wrong(f"{name} committed {since} already")

    def presented(self):
        app, t, frame = self.last
        self.look()
        return [s for s, number in app.shown if s >= t and frame is not None and number == frame]

    def do_presented(self):
        """The desktop told the app that the picture of `committed` was on screen."""
        def holds():
            told = self.presented()
            if not told:
                raise Wrong(f"that commit was not presented, its frame is {self.last[2]}")
            return told[0]
        self.steps[-1]["presented"] = round((self.until(holds) - self.mark) * 1000)

    def do_unpresented(self):
        if self.presented():
            raise Wrong("that commit was presented already")

    def do_signal(self, name, what):
        os.killpg(self.names[name].child.pid, getattr(signal, "SIG" + what))

    def do_restart_shell(self):
        """Kills the shell, and waits until another one shows itself."""
        def shells():
            found = set()
            for p in Path("/proc").glob("[0-9]*/exe"):
                try:
                    if os.readlink(p) == "/tmp/shell":
                        found.add(int(p.parent.name))
                except OSError:
                    pass
            return found
        old = shells()
        if not old:
            raise Wrong("there is no shell")
        for pid in old:
            os.kill(pid, signal.SIGKILL)
        def ready():
            now = shells()
            if not now or now & old or not self.look().get("shell_ready"):
                raise Wrong(f"no other shell is ready: {now}, was {old}")
        self.until(ready, 15)

    def do_typed(self, name, text):
        """What the program in the terminal read since it started."""
        path = Path(f"/tmp/run/typed.{self.apps.index(self.names[name])}")
        def holds():
            now = path.read_text() if path.exists() else ""
            if now != text:
                raise Wrong(f"{name} read {now!r}, wanted {text!r}")
        self.until(holds)

    def do_print(self):
        look = self.look()
        for kind in ("windows", "workspaces", "monitors"):
            for row in look[kind]:
                print(self.step, kind, json.dumps(row), file=sys.stderr, flush=True)

    # ---- the line to the script

    def answer(self):
        while True:
            with open(home / "ask") as f:
                words = f.read().split()
            try:
                getattr(self, "do_" + words[0])(*words[1:])
                said = "ok"
            except Exception as e:
                said = f"{self.step}: {' '.join(words)}: {e if isinstance(e, Wrong) else repr(e)}"
            (out / "steps.json").write_text(json.dumps(self.steps, indent=1) + "\n")
            with open(home / "answer", "w") as f:
                f.write(said.replace("\n", " ") + "\n")


desk = Desk()
desk.serve()
for name in ("ask", "answer"):
    os.mkfifo(home / name)
threading.Thread(target=desk.answer, daemon=True).start()
GLib.MainLoop().run()
