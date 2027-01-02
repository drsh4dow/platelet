"""Stands beside the desktop in tools/test-agents-walk: what desk.py is, and the real harness with a stand-in for its model.

What the harness was told comes from its own request to the model. Whether it is true comes from elsewhere: the files on the
disk, what a program wrote at its end, the Wayland logs of the apps, and pictures that the desktop made for the script.
"""
import json, os, re, select, subprocess, sys, threading, time
from pathlib import Path

sys.path[:0] = ["/tmp/source", "/tmp/files-walk"]
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
import desk
from clients import CLIENTS, TASK
from course import Course
from desk import Desk, Wrong
from model import Model, serve

HOME = Path("/home/walk")
GONE = re.compile(r"Access denied|Access was interrupted|No such tool|not found|not connected|closed|not available|unknown|disconnected", re.I)


class Picture:
    def __init__(self, path=None, data=None):
        if data:
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            loader.write(data)
            loader.close()
            self.buf = loader.get_pixbuf()
        else:
            self.buf = GdkPixbuf.Pixbuf.new_from_file(str(path))
        self.w, self.h, self.row, self.n = self.buf.get_width(), self.buf.get_height(), self.buf.get_rowstride(), self.buf.get_n_channels()
        self.bytes = self.buf.get_pixels()

    def at(self, x, y):
        i = y * self.row + x * self.n
        return self.bytes[i:i + 3]


def far(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


class Agents(Desk):
    places = {"documents": (289, 110), "remark": (190, 177), "power": (1363, 14), "logo": (24, 14), "favorite": (720, 390), "header": (420, 30), "beyond": (2700, 300)}

    def __init__(self, program, fault):
        super().__init__()
        work = HOME / "work"
        work.mkdir()
        self.client, self.fault = CLIENTS[program](HOME, work), fault
        self.reached, self.gates, self.trouble = set(), set(), None
        self.answers, self.locked, self.pictures, self.looked, self.other = {}, {}, {}, None, None
        self.moved = threading.Condition()
        serve(self, "/tmp/out/requests.log")
        self.begin(Course.live)

    # ---- the stand-in for the model. serve() asks this object, so that a harness that starts again meets the next course.

    def begin(self, part):
        def course(model):
            try:
                part(Course(self, model))
            except Exception as e:
                self.trouble = f"{type(e).__name__}: {e}"
                with self.moved:
                    self.moved.notify_all()
                model.say("Something is wrong.")
        self.model = Model(self.client, course, "/tmp/out/calls.jsonl")

    def take(self, kind, body):
        return self.model.take(kind, body)

    # ---- for the course

    def turn(self, name):
        with self.moved:
            self.moved.wait_for(lambda: name in self.gates)

    def did(self, name):
        with self.moved:
            self.reached.add(name)
            self.moved.notify_all()

    def note(self, what, value):
        self.steps[-1][what] = value

    def until_there(self, path):
        self.until_file(HOME / path)

    def until_file(self, path):
        end = time.monotonic() + 15
        while not Path(path).exists():
            if time.monotonic() > end:
                raise Wrong(f"{path} never came")
            time.sleep(0.05)

    def picture(self, name, answer):
        if len(answer.pictures) != 1:
            raise Wrong(f"{len(answer.pictures)} pictures came with {answer.text[:200]}")
        self.pictures[name] = answer.pictures[0]
        Path(f"/tmp/out/{name}.png").write_bytes(answer.pictures[0])

    # ---- programs

    def surroundings(self, asked):
        Path("/tmp/run/how.json").write_text(json.dumps({"env": self.client.env, "words": self.client.words(TASK)}))
        return {**super().surroundings(asked), "PATH": "/tmp/bin:/usr/bin", "DBUS_SESSION_BUS_ADDRESS": "unix:path=/tmp/run/bus", "GSETTINGS_BACKEND": "memory",
                "GDK_DEBUG": "no-portals", "GDK_BACKEND": "wayland", "GSK_RENDERER": "cairo"}

    # ---- the questions of the script

    def do_let(self, name):
        with self.moved:
            self.gates.add(name)
            self.moved.notify_all()

    def do_did(self, name, limit="60"):
        with self.moved:
            self.moved.wait_for(lambda: name in self.reached or self.trouble, float(limit))
        if name not in self.reached:
            raise Wrong(f"the agent never came to {name}: {self.trouble or self.model.pending}")

    def do_gone(self, name):
        def holds():
            if any((w["id"], w["generation"]) == self.ids[name] for w in self.look()["windows"]):
                raise Wrong(f"{name} is still there")
        self.until(holds)
        del self.ids[name], self.names[name]

    def tokens(self):
        return sorted(p.stem for p in (self.folder() / ".local/state/platelet-pairings").glob("*.token"))

    def do_untouched(self):
        """No file of any harness has changed, and nobody is paired."""
        for path, text in self.client.before.items():
            if path.read_bytes() != text:
                raise Wrong(f"{path} has changed")
        if self.client.title in self.tokens():
            raise Wrong(f"paired: {self.tokens()}")

    def do_set_up(self):
        """One entry of ours came, everything else is as it was, and it says nothing secret."""
        def holds():
            now = self.client.file.read_text()
            if self.tokens() != [self.client.title] or "PLATELET_MCP_TOKEN_FILE" not in now:
                raise Wrong(f"no entry yet, paired: {self.tokens()}")
            return now
        now = self.until(holds)
        was = self.client.before[self.client.file].decode()
        key = next((self.folder() / ".local/state/platelet-pairings").glob("*.token")).read_text().strip()
        if key in now:
            raise Wrong("the credential is in the file")
        # Whatever was there is still there, in its order. Only a comma can have come.
        rest = iter(now.replace(",", "").splitlines())
        lost = [line for line in was.replace(",", "").splitlines() if line not in rest]
        if lost:
            raise Wrong(f"lines went missing: {lost}")
        Path("/tmp/out/entry.txt").write_text(now)

    def do_restored(self):
        """After its removal its credential is gone, and the person has every file back."""
        def holds():
            if self.client.title in self.tokens():
                raise Wrong("its credential is still there")
            for path in self.client.before:
                now = path.read_bytes()
                if not self.client.is_back(path, now):
                    raise Wrong(f"{path} is not as it was: {now[-400:]}")
        self.until(holds)

    def do_waits(self):
        """The harness has made its first call, and nobody gave it anything for some time."""
        def called():
            if not self.model.pending or self.model.pending[0] != "call":
                raise Wrong(f"no call came yet: {self.model.pending}, {self.trouble}")
        self.until(called, 40)
        # A harness needs a moment for its bridge, and then the question for its veil.
        time.sleep(3)
        if "access" in self.reached:
            raise Wrong("it got an answer that nobody allowed")

    def do_question(self, path):
        """A person sees the question: its card in the middle of the monitor, with words on it and both buttons."""
        p = Picture(path)
        x, y = p.w // 2, p.h // 2
        edge, ground, deny, allow = (69, 71, 90), (30, 30, 46), (77, 79, 102), (42, 43, 60)
        parts = {"left edge": (x - 210, y, edge), "left": (x - 206, y, ground), "right": (x + 204, y, ground), "above": (x, y - 118, ground), "below": (x, y + 116, ground),
                 "Deny": (x - 175, y + 68, deny), "between": (x, y + 80, ground), "Allow": (x + 15, y + 68, allow)}
        missing = [name for name, (px, py, color) in parts.items() if far(p.at(px, py), color) > 2]
        words = sum(sum(p.at(px, py)) > 420 for py in range(y - 40, y + 45) for px in range(x - 190, x + 190))
        if missing or words < 1000:
            raise Wrong(f"no question can be seen: {', '.join(missing) or 'every part'} missing or empty, {words} light places")

    def do_menu(self, state, path):
        """The bar's menu for integrations is a card at the right edge, where only the wallpaper is behind it."""
        p = Picture(path)
        there = [far(p.at(p.w - 12, y), (30, 30, 46)) <= 2 for y in (60, 80, 110)]
        if there != [state == "open"] * 3:
            raise Wrong(f"the menu isn't {state} in {path}: {there}")

    def do_sign(self, path):
        """The bar shows its sign for integrations as long as one is connected, also without a window of the harness."""
        p = Picture(path)
        light = sum(sum(p.at(x, y)) > 420 for y in range(4, 25) for x in range(p.w - 160, p.w - 136))
        if (light > 20) != (self.client.leaves > 0):
            raise Wrong(f"{light} light places where the sign is, and {self.client.leaves} bridges are left")

    def do_there(self, path, *absent):
        self.until_file(HOME / path)
        if absent and (HOME / absent[0]).exists():
            raise Wrong(f"{absent[0]} is still there")

    def do_says(self, path, *words):
        self.until_file(path)
        now = Path(path).read_text().strip()
        if now != " ".join(words):
            raise Wrong(f"{path} says {now!r}")

    def do_covered(self, name, before):
        """The agent's picture of a covered window shows what the desktop itself showed of it before it was covered."""
        w = self.window(name, self.look())
        mine, shown = Picture(data=self.pictures["covered"]), Picture(before)
        if (mine.w, mine.h) != (w["w"], w["h"]):
            raise Wrong(f"its picture is {mine.w}x{mine.h}, the window {w['w']}x{w['h']}")
        spots = [(x, y) for y in range(12, w["h"] - 12, 3) for x in range(12, w["w"] - 12, 3)]
        wrong = [s for s in spots if far(mine.at(*s), shown.at(w["x"] + s[0], w["y"] + s[1])) > 24]
        colors = {mine.at(*s) for s in spots}
        if len(wrong) > len(spots) * 0.02 or len(colors) < 20:
            raise Wrong(f"{len(wrong)} of {len(spots)} places differ, {len(colors)} colors, such as {wrong[:3]}")
        self.steps[-1]["places that differ"] = f"{len(wrong)} of {len(spots)}"

    def heard(self):
        self.look()
        return {n: [k for t, k, s in a.keys if t >= self.mark and s == 1] for n, a in self.names.items()}

    def do_writing(self, name, code):
        """The agent's letters arrive at this app and at no other."""
        def holds():
            got = {n: len(k) for n, k in self.heard().items() if int(code) in k}
            if list(got) != [name] or got[name] < 5:
                raise Wrong(f"letters came to {got}, wanted {name}")
        self.until(holds, 20)

    def do_stopped(self, name, code, *last):
        """Not all of them came, nothing came after the person's own key, and no other app heard a thing."""
        time.sleep(0.5)
        got = self.heard()
        mine = got.pop(name)
        count = mine.count(int(code))
        if not 5 <= count < 1000 or mine[count:] != [int(k) for k in last] or any(got.values()):
            raise Wrong(f"{name} heard {count} letters and then {mine[count:][:9]}, the others {got}")
        self.steps[-1]["letters before it stopped"] = count

    def do_told(self, moment, *words):
        """What the harness handed to its model."""
        if " ".join(words) not in self.answers[moment]:
            raise Wrong(f"{moment}: it was told {self.answers[moment]!r}")

    def do_sees(self, name):
        """The harness' own last look has this window where the desktop has it."""
        def holds():
            look = self.look()
            w = self.window(name, look)
            shown = next((m for m in look["monitors"] if m["output"] == w["output"]), None)
            if not shown:
                raise Wrong(f"{name} is on no monitor")
            mine = next((v for v in self.looked["windows"] if v["window"].startswith("{}.{}.".format(*self.ids[name]))), None)
            if not mine:
                raise Wrong(f"{name} is not in {self.looked}")
            monitor = next(s["monitor"] for s in self.looked["workspaces"] if s["workspace"] == mine["workspace"])
            facts = ("w", "h", "floating", "focused")
            told = [monitor, mine["x"], mine["y"], *(mine[k] for k in facts)]
            # It is told the places of the whole desktop.
            now = [shown["connector"], shown["x"] + w["x"], shown["y"] + w["y"], *(w[k] for k in facts)]
            if told != now:
                raise Wrong(f"{name} is {now}, and it was told {told}")
        self.until(holds)

    def do_shut_out(self):
        """While it was locked, every call was refused, and no picture and no text came."""
        for tool, (text, pictures) in self.locked.items():
            if pictures or not re.search("Desktop access is paused|Access was interrupted", text):
                raise Wrong(f"{tool} brought {pictures} pictures and {text!r}")
        if len(self.locked) != 6:
            raise Wrong(f"only {list(self.locked)} were tried")

    def do_refused(self, moment):
        """Neither a look nor an act, in whatever words the harness has for it."""
        for what in (moment, moment + " act"):
            text = self.answers[what]
            if "windows" in text or "Opened" in text or not GONE.search(text):
                raise Wrong(f"{what}: it was told {text!r}")

    def do_again(self):
        self.begin(Course.later)

    def do_said(self, *words):
        """The turn is over, and the harness showed its last words."""
        def holds():
            if not self.model.pending or self.model.pending[0] != "say":
                raise Wrong(f"it still works: {self.model.pending}, {self.trouble}")
        self.until(holds)

    # ---- another integration, a plain MCP client, to see that nothing of the first one's ends reaches it

    def do_neighbour(self):
        env = {**os.environ, "HOME": str(self.folder()), "XDG_RUNTIME_DIR": str(self.folder())}
        subprocess.run(["/tmp/shell", "--pair", "Neighbour"], env=env, check=True, timeout=5)
        key = (self.folder() / ".local/state/platelet-pairings/Neighbour.token").read_text()
        self.other = subprocess.Popen(["/tmp/shell", "--mcp"], env={**env, "PLATELET_MCP_TOKEN": key}, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.ask_other("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "Neighbour", "version": "1"}})
        self.other.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "desktop_access", "arguments": {}}}) + "\n")
        self.other.stdin.flush()
        time.sleep(1)

    def hear_other(self, limit=10):
        if not select.select([self.other.stdout], [], [], limit)[0]:
            raise Wrong("the neighbour got no answer")
        return json.loads(self.other.stdout.readline())["result"]

    def ask_other(self, method, params):
        self.other.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n")
        self.other.stdin.flush()
        return self.hear_other()

    def do_neighbour_allowed(self):
        if self.hear_other()["content"][0]["text"] != "Connected":
            raise Wrong("the neighbour was not let in")

    def do_neighbour_works(self):
        told = self.ask_other("tools/call", {"name": "desktop_look", "arguments": {}})
        if '"windows"' not in told["content"][0]["text"]:
            raise Wrong(f"the neighbour was told {told}")

    def do_closed(self):
        self.do_bridges(self.client.leaves)

    def do_bridges(self, count):
        """So many processes of the harness' own bridge run, the neighbour's not counted."""
        def holds():
            found = 0
            for p in Path("/proc").glob("[0-9]*/cmdline"):
                try:
                    words = p.read_bytes().split(b"\0")
                except OSError:
                    continue
                found += b"--mcp" in words and int(p.parent.name) != (self.other.pid if self.other else 0)
            if found != int(count):
                raise Wrong(f"{found} bridges run")
        self.until(holds, 15)


if __name__ == "__main__":
    assert not Path("/run/user").exists() and os.listdir("/home") == ["walk"] and not os.listdir("/root"), "the host is in reach"
    links = [line.split(":")[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]]
    assert links == ["lo"], f"a network is in reach: {links}"
    desk.main(Agents(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""))
