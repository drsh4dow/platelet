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
# libwayland says when in milliseconds or, since 1.24, as the time of day in UTC.
LINE = re.compile(r"^\[ *(?:(\d+):(\d+):)?(\d+)\.(\d+)\] +(?:\{[^}]*\} +)?(?:discarded )?(-> )?([a-z_0-9]+)[@#](\d+)\.([a-z_0-9]+)\((.*)\)$")


class Wrong(Exception):
    pass


def check_memory(folder):
    """An app stops inside every line of its Wayland log that the disk is too busy to take, and then looks as if it hung."""
    mounts = [line.split() for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    kind = {m[4]: m[m.index("-") + 1] for m in mounts}[str(folder)]
    if kind != "tmpfs":
        raise Wrong(f"the apps' logs have to be in memory, and {folder} is on {kind}")


class App:
    """One program that the launcher started, and everything that its log says."""

    def __init__(self, words, child, log):
        self.words, self.child, self.log = words, child, log
        self.at, self.rest = 0, ""
        self.keys, self.commits, self.shown, self.entered, self.pointed = [], [], [], False, False
        self.asked, self.acked, self.root, self.pending = None, None, None, {}
        self.buffers, self.buffer = {}, None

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
            hours, minutes, whole, us, sent, kind, number, what, args = m.groups()
            if hours:
                t, again = int(hours) * 3600 + int(minutes) * 60 + int(whole) + int(us) / 1e6, 86400
            else:
                # The lower 32 bits of the microseconds.
                t, again = int(whole) / 1e3 + int(us) / 1e6, 2 ** 32 / 1e6
            t += round((now - t) / again) * again
            self.hear(t, bool(sent), kind, number, what, args)

    def hear(self, t, sent, kind, number, what, args):
        if kind == "wl_keyboard" and what == "key":
            _, _, key, state = [a.strip() for a in args.split(",")]
            self.keys.append((t, int(key), int(state)))
        elif kind == "wl_keyboard" and what in ("enter", "leave"):
            self.entered = what == "enter"
        elif kind == "wl_pointer" and what in ("enter", "leave"):
            self.pointed = what == "enter"
        elif kind == "xdg_wm_base" and what == "get_xdg_surface" and self.root is None:
            self.root = re.search(r"wl_surface[@#](\d+)", args)[1]
        elif kind == "xdg_toplevel" and what == "configure":
            w, h = args.split(",")[:2]
            self.asked = (int(w), int(h))
        elif kind == "xdg_surface" and what == "ack_configure":
            self.acked = self.asked
        elif kind == "wl_shm_pool" and what == "create_buffer":
            buffer, _, w, h, _, _ = args.split(",")
            self.buffers[re.search(r"[@#](\d+)", buffer)[1]] = (int(w), int(h))
        elif kind == "wl_surface" and number == self.root and sent:
            if what == "frame":
                self.pending["frame"] = re.search(r"wl_callback[@#](\d+)", args)[1]
            elif what == "attach":
                buffer = re.search(r"wl_buffer[@#](\d+)", args)
                self.buffer = self.buffers.get(buffer[1]) if buffer else None
            elif what == "commit":
                self.commits.append((t, self.acked, self.buffer, self.pending.pop("frame", None)))
        elif kind == "wl_callback" and what == "done":
            self.shown.append((t, number))


class Desk:
    def __init__(self):
        self.apps, self.names, self.ids, self.kept = [], {}, {}, {}
        self.mark, self.step, self.steps, self.last = time.time(), "", [], None
        self.jobs = 0

    # ---- the user's systemd

    def surroundings(self, asked):
        """The environment of the next program."""
        env = {"PATH": "/usr/bin", "HOME": "/home/walk", "XDG_RUNTIME_DIR": str(self.folder()), "XDG_DATA_DIRS": os.environ["XDG_DATA_DIRS"],
               "XDG_CACHE_HOME": "/tmp/cache", "LANG": "C.UTF-8", "LIBGL_ALWAYS_SOFTWARE": "1", "LD_LIBRARY_PATH": "/tmp/apps",
               "PLATELET_FONTS": "/tmp/fonts", "VK_DRIVER_FILES": os.environ["VK_DRIVER_FILES"]}
        return {**env, **asked, "SHELL": "/tmp/source/terminal", "WAYLAND_DEBUG": "client", "TYPED": f"/tmp/run/typed.{len(self.apps)}"}

    def call(self, conn, sender, path, interface, method, params, ask):
        if method == "Subscribe":
            ask.return_value(None)
            return
        unit, _, properties, _ = params.unpack()
        print("asked to start", unit, file=sys.stderr, flush=True)
        properties = dict(properties)
        assert properties["Type"] == "exec", properties["Type"]
        [(_, words, _)] = properties["ExecStartEx"]
        env = self.surroundings(dict(v.split("=", 1) for v in properties.get("Environment", [])))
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
        # It leaves the bus as soon as nobody holds it.
        self.conn = conn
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
        """All times are in milliseconds. `lasted` has the waiting and the pictures of the script in it."""
        self.do_end()
        self.step, self.mark = " ".join(words), time.time()
        self.began = self.mark
        self.steps.append({"step": self.step})

    def do_end(self):
        if self.steps:
            self.steps[-1]["lasted"] = round((time.time() - self.began) * 1000)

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

    def do_exceeds(self, name, w, h):
        def holds():
            now = self.window(name, self.look())
            if now["w"] <= int(w) or now["h"] <= int(h):
                raise Wrong(f"{name} is {now['w']}x{now['h']}, no larger than {w}x{h}")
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
            # A chord goes down and comes up in another order than single keys.
            if {n: sorted(k) for n, k in got.items()} != {n: sorted(wanted) if n == name else [] for n in got}:
                raise Wrong(f"keys came to {got}, wanted {wanted} for {name}")
        if name == "nobody":
            # Nothing announces that a key will never come.
            time.sleep(0.3)
            return holds()
        self.until(holds)

    def do_keep(self, name, what):
        """Remembers the workspace of this window: its home monitor and its number there, which a guest keeps."""
        w = self.window(name, self.look())
        self.kept[what] = (w["home_id"], w["workspace"])

    def do_kept(self, name, what, host, home):
        """The window is on the same workspace as remembered, on the monitor `host`, as a guest of `home` or `-`."""
        def holds():
            look = self.look()
            w = self.window(name, look)
            [space] = [s for s in look["workspaces"] if (s["home_id"], s["number"]) == (w["home_id"], w["workspace"])]
            connector = next((m["connector"] for m in look["monitors"] if m["output"] == space["output"]), "nowhere")
            now, wanted = ((w["home_id"], w["workspace"]), connector, space["guest_of"] or "-"), (self.kept[what], host, home)
            if now != wanted:
                raise Wrong(f"{name} is on workspace {now}, wanted {wanted}")
        self.until(holds)

    def do_left(self, name, what):
        w = self.window(name, self.look())
        if (w["home_id"], w["workspace"]) == self.kept[what]:
            raise Wrong(f"{name} is still on that workspace")

    def do_shows(self, connector, what):
        """This monitor shows the workspace that was remembered."""
        def holds():
            look = self.look()
            outputs = [m["output"] for m in look["monitors"] if m["connector"] == connector]
            now = [(s["home_id"], s["number"]) for s in look["workspaces"] if s["output"] in outputs and s["shown"]]
            if now != [self.kept[what]]:
                raise Wrong(f"{connector} shows {now}, wanted {self.kept[what]}")
        self.until(holds)

    def do_committed(self, name, w, h):
        """Since the last mark the app committed a picture of that size. Notes how long that took."""
        app = self.names[name]
        def fits(asked, drawn):
            # A terminal draws whole letters only, and its title bar apart.
            return asked and drawn and all(abs(a - int(b)) <= 1 and 0 <= int(b) - d + 1 < 42 for a, d, b in zip(asked, drawn, (w, h)))
        def holds():
            self.look()
            since = [c for c in app.commits if c[0] >= self.mark]
            fit = [c for c in since if fits(c[1], c[2])]
            if not fit:
                raise Wrong(f"{name} committed {[c[1:3] for c in since][-6:]} since then, wanted {w}x{h}")
            return fit[0]
        t, _, _, frame = self.until(holds)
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

    def do_apart(self, first, second, ms):
        """Two moments of this step were at least that many milliseconds apart."""
        gap = self.steps[-1][second] - self.steps[-1][first]
        if gap < int(ms):
            raise Wrong(f"{second} came {gap} ms after {first}, wanted {ms}")

    def do_held(self, name):
        """The desktop has the window in its hand: the app asked for that, and hears no more of the pointer."""
        def holds():
            self.look()
            if self.names[name].pointed:
                raise Wrong(f"{name} still has the pointer")
        self.until(holds)

    def do_over(self, name):
        """The pointer is over this app and over no other, so a click would reach it there."""
        def holds():
            self.look()
            over = [n for n, a in self.names.items() if a.pointed and a.child.poll() is None]
            if over != [name]:
                raise Wrong(f"the pointer is over {over}, wanted {name}")
        self.until(holds)

    def do_signal(self, name, what):
        os.killpg(self.names[name].child.pid, getattr(signal, "SIG" + what))

    def shells(self):
        found = set()
        for p in Path("/proc").glob("[0-9]*/exe"):
            try:
                # An integration's bridge is the same program, and lives as long as its harness.
                if os.readlink(p) == "/tmp/shell" and b"--mcp" not in (p.parent / "cmdline").read_bytes():
                    found.add(int(p.parent.name))
            except OSError:
                pass
        return found

    def do_signal_shell(self, what):
        for pid in self.shells():
            os.kill(pid, getattr(signal, "SIG" + what))

    def do_restart_shell(self):
        """Kills the shell, and waits until another one shows itself."""
        old = self.shells()
        if not old:
            raise Wrong("there is no shell")
        for pid in old:
            os.kill(pid, signal.SIGKILL)
        def ready():
            now = self.shells()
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

    def doing(self):
        """What each app was doing when an answer was wrong: one that hangs can't hear that it lost the keyboard."""
        for name, app in self.names.items():
            print(f"{name}: ended with {app.child.poll()}, last heard {time.time() - os.stat(app.log).st_mtime:.1f} s ago", file=sys.stderr)
            for task in sorted(Path(f"/proc/{app.child.pid}/task").glob("*")):
                try:
                    stat = (task / "stat").read_text().rsplit(")", 1)[1].split()
                    waits = (task / "wchan").read_text()
                    call = (task / "syscall").read_text().split()[0]
                    if stat[0] != "S" or task.name == str(app.child.pid) or int(stat[11]) > 50:
                        print(f"  {task.name} {(task / 'comm').read_text().strip()} {stat[0]} in {waits}, call {call}, cpu {int(stat[11]) + int(stat[12])}", file=sys.stderr)
                except OSError:
                    pass
        print("load", open("/proc/loadavg").read().strip(), file=sys.stderr, flush=True)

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
                self.doing()
            if said != "ok" and os.environ.get("WALK_SURVEY"):
                print("wrong:", said, file=sys.stderr, flush=True)
                said = "ok"
            (out / "steps.json").write_text(json.dumps(self.steps, indent=1) + "\n")
            with open(home / "answer", "w") as f:
                f.write(said.replace("\n", " ") + "\n")


def main(desk):
    check_memory(out)
    desk.serve()
    for name in ("ask", "answer"):
        os.mkfifo(home / name)
    threading.Thread(target=desk.answer, daemon=True).start()
    GLib.MainLoop().run()


if __name__ == "__main__":
    main(Desk())
