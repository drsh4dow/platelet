"""What the stand-in model does, one call after another. It knows the task, and where Files keeps its folders.

`desk.turn(NAME)` waits until the script lets it go on, and `desk.did(NAME)` tells the script how far it is.
"""
import json, time

LETTERS = 1000


class Lost(Exception):
    """What came back is not what the course needs."""


class Course:
    def __init__(self, desk, model):
        self.desk, self.model = desk, model

    def once(self, tool, **arguments):
        return self.model.call("desktop_" + tool, **arguments)

    def call(self, tool, **arguments):
        """As a model would: after a refusal it looks again. It never repeats a call that was interrupted."""
        end = time.monotonic() + 20
        while True:
            a = self.once(tool, **{k: v() if callable(v) else v for k, v in arguments.items()})
            if "Nothing was done" not in a.text or time.monotonic() > end:
                break
            time.sleep(0.2)
        if "Nothing was done" in a.text or "Access" in a.text or "ERROR" in a.text:
            raise Lost(f"{tool}: {a.text}")
        return a

    def windows(self):
        self.desk.looked = self.call("look").data()
        return self.desk.looked["windows"]

    def window(self, title, limit=20):
        """The window as it is now. A name of a window is good only for that moment."""
        end = time.monotonic() + limit
        while True:
            all = self.windows()
            found = [w for w in all if title in (w["title"], w["app"])]
            if len(found) == 1:
                return found[0]
            if time.monotonic() > end:
                raise Lost(f"{len(found)} windows called {title}: {[(w['title'], w['app']) for w in all]}")
            time.sleep(0.3)

    def named(self, title):
        return lambda: self.window(title)["window"]

    def settled(self, title):
        """Its first size can still change right after it opened. A harness changes its title all the time."""
        before = self.window(title)
        while True:
            time.sleep(0.4)
            now = self.window(title)
            if now["window"] == before["window"]:
                return now
            before = now

    def click(self, title, x, y, count=1):
        """A place inside the window."""
        w = self.window(title)
        self.call("click", window=self.named(title), x=w["x"] + x, y=w["y"] + y, count=count)

    def opens(self, title, folder, x, y):
        """A double click, and a look at what came of it. Drawing in memory can hold the desktop for longer than two clicks may be apart."""
        for tries in range(1, 6):
            self.click(title, x, y, count=2)
            time.sleep(1)
            if self.window(title)["title"] == folder:
                self.desk.note("double clicks", tries)
                return
        raise Lost(f"{folder} never opened")

    def drags(self, title, x, y, goes):
        """Takes the window by its header and lets go at a place of the desktop. An app that is slow to ask for the move misses it."""
        for tries in range(1, 6):
            before = self.window(title)
            header = self.desk.places["header"]
            told = self.call("drag", window=before["window"], x=before["x"] + header[0], y=before["y"] + header[1], to_x=x, to_y=y)
            if goes(now := self.settled(title)):
                self.desk.note("drags", tries)
                return now
        raise Lost(f"{title} never went to {x} {y}: {told.text}, {now}")

    def carries(self, title):
        """Towards a monitor that goes away meanwhile. That interrupts it, and nothing is repeated then."""
        header, beyond = self.desk.places["header"], self.desk.places["beyond"]
        for _ in range(5):
            before = self.window(title)
            told = self.once("drag", window=before["window"], x=before["x"] + header[0], y=before["y"] + header[1], to_x=beyond[0], to_y=beyond[1])
            if "Done" not in told.text or self.settled(title)["x"] != before["x"]:
                break
        self.desk.answers["carry"] = told.text
        self.settled(title)
        self.desk.did("carried")

    def closes(self, **window):
        """Escape, and what it is for goes as soon as the key is down. That is no interruption."""
        end = time.monotonic() + 20
        while "The person is using it" in (told := self.once("press", keys="Escape", **window).text) and time.monotonic() < end:
            time.sleep(0.2)
        if "Done. The target is gone now" not in told:
            raise Lost(f"Escape: {told}")

    def control(self, title, name, role):
        rows = self.call("controls", window=self.named(title), role=role).data()["controls"]
        found = [c for c in rows if c["name"] == name]
        if len(found) != 1:
            raise Lost(f"{len(found)} of {role} {name}: {self.call('controls', window=self.named(title)).text[:3000]}")
        return found[0]["control"]

    # ---- the task

    def live(self):
        files, note, seen = "io.github.drsh4dow.platelet.files", "Tax note", self.desk
        first = self.once("look")
        if '"windows"' not in first.text:
            raise Lost(f"the first look: {first.text}")
        seen.did("access")

        seen.turn("open")
        # As with a mouse: the logo, a look at what came, and the favorite in it.
        self.call("click", x=seen.places["logo"][0], y=seen.places["logo"][1])
        time.sleep(0.5)
        seen.picture("launcher", self.call("capture", monitor="DP-1"))
        self.call("click", x=seen.places["favorite"][0], y=seen.places["favorite"][1])
        self.settled(files)
        seen.did("favorite")
        seen.turn("snap")
        self.drags(files, 4, 400, lambda w: w["x"] == 0)
        seen.did("snapped")
        seen.turn("tile")
        self.call("arrange", window=self.named("foot"), how="tile")
        self.call("arrange", window=self.named(files), how="tile")
        self.settled(files)
        seen.did("tiled")
        seen.turn("float")
        self.call("arrange", window=self.named(files), how="float")
        self.call("arrange", window=self.named("foot"), how="float")
        self.call("move", window=self.named(files), x=470, y=60)
        self.call("resize", window=self.named(files), w=940, h=640)
        self.settled(files)
        seen.did("open")

        seen.turn("files")
        self.call("focus", window=self.named(files))
        self.opens(files, "Documents", *seen.places["documents"])
        self.call("press", window=self.named(files), keys="Ctrl+Shift+N")
        time.sleep(0.5)
        self.call("type", window=self.named(files), text="Taxes\n")
        seen.until_there("Documents/Taxes")
        self.call("press", window=self.named(files), keys="Ctrl+L")
        self.call("type", window=self.named(files), text="~/Downloads/Invoice.pdf\n")
        self.window("Downloads")
        time.sleep(0.7)
        seen.did("chosen")
        seen.turn("carry")
        self.carries(files)
        seen.turn("move")
        self.call("press", window=self.named(files), keys="Ctrl+X")
        self.call("press", window=self.named(files), keys="Ctrl+L")
        self.call("type", window=self.named(files), text="~/Documents/Taxes\n")
        self.window("Taxes")
        self.call("press", window=self.named(files), keys="Ctrl+V")
        seen.until_there("Documents/Taxes/Invoice.pdf")
        seen.did("moved")
        seen.turn("carry-again")
        self.drags(files, *seen.places["beyond"], lambda w: w["x"] >= 1440)
        seen.did("carried-again")
        seen.turn("home")
        home = next(s["workspace"] for s in seen.looked["workspaces"] if s["monitor"] == "DP-1" and s["shown"])
        self.call("move", window=self.named(files), workspace=home)
        self.call("move", window=self.named(files), x=470, y=60)
        self.settled(files)
        seen.did("home")

        seen.turn("note")
        self.call("open", app="Tax note")
        self.settled(note)
        self.call("move", window=self.named(note), x=500, y=300)
        self.settled(note)
        amount = self.control(note, "Amount", "text box")
        self.call("use", window=self.named(note), control=amount, text="42.50")
        seen.did("noted")

        seen.turn("cover")
        # A picture of Files without the keyboard and with nothing over it, to compare with.
        self.call("move", window=self.named(note), x=20, y=500)
        self.call("focus", window=self.named(note))
        self.settled(note)
        seen.did("uncovered")
        seen.turn("covering")
        self.call("arrange", window=self.named("foot"), how="maximize")
        self.call("focus", window=self.named("foot"))
        time.sleep(0.5)
        seen.picture("covered", self.call("capture", window=self.named(files)))
        seen.did("covered")
        seen.turn("restore")
        self.call("arrange", window=self.named("foot"), how="restore")
        self.settled("foot")
        seen.did("restored")

        # The person takes over in the middle.
        seen.turn("remark")
        remark = self.control(note, "Remark", "text box")
        self.call("focus", window=self.named(note))
        self.call("use", window=self.named(note), control=remark, text="x")
        target = "foot" if seen.fault == "wrong-window" else note
        self.click(note, *seen.places["remark"])
        seen.did("writes")
        if target != note:
            self.call("focus", window=self.named(target))
        seen.answers["person"] = self.once("type", window=self.window(target)["window"], text="c" * LETTERS).text
        seen.did("stopped")

        # It looks again and writes it anew. Then the person locks.
        seen.turn("again")
        self.call("use", window=self.named(note), control=remark, text="y")
        self.click(note, *seen.places["remark"])
        seen.did("writes-again")
        seen.answers["lock"] = self.once("type", window=self.window(note)["window"], text="d" * LETTERS).text
        seen.did("locked-out")
        told = {}
        for tool, arguments in (("look", {}), ("capture", {"monitor": "DP-1"}), ("read_clipboard", {}), ("type", {"text": "platelet\n"}),
                                ("press", {"keys": "Return"}), ("open", {"app": "Files"})):
            told[tool] = self.once(tool, **arguments)
        seen.locked = {k: (a.text, len(a.pictures)) for k, a in told.items()}
        seen.did("tried")

        seen.turn("unlocked")
        self.back()
        self.call("use", window=self.named(note), control=self.control(note, "Remark", "text box"), text="paid")
        seen.did("written")

        # The shell is gone for a moment.
        seen.turn("no-shell")
        seen.answers["no-shell"] = self.once("look").text
        seen.did("no-shell")
        self.back()
        self.call("use", window=self.named(note), control=self.control(note, "OK", "button"))
        seen.until_file("/tmp/run/noted")
        self.call("focus", window=self.named(files))
        seen.did("ended")
        self.model.say("Invoice.pdf is in Documents/Taxes now, and the note says 42.50, paid.")
        raise Lost("the person never wrote here again")

    def back(self):
        """Until it may see the desktop again, for as long as a person needs."""
        end = time.monotonic() + 60
        while '"windows"' not in (a := self.once("look")).text:
            if time.monotonic() > end:
                raise Lost(f"access never came back: {a.text}")
            time.sleep(0.3)

    # ---- the same harness, started again later

    def later(self):
        seen = self.desk
        first = self.once("look")
        if '"windows"' not in first.text:
            raise Lost(f"the first look: {first.text}")
        seen.did("returned")
        for moment in ("disconnected", "resumed", "sign", "revoked"):
            seen.turn(moment)
            if moment == "resumed":
                self.back()
            elif moment == "sign":
                # The menu for the end of the session, and away again. The terminal it runs in had the keyboard.
                self.call("click", x=seen.places["power"][0], y=seen.places["power"][1])
                self.closes()
                # The same with a window of a real app.
                self.call("open", app="Tax note")
                note = self.settled("Tax note")
                self.closes(window=note["window"])
                if any(w["title"] == "Tax note" for w in self.windows()):
                    raise Lost("the note is still there")
            else:
                time.sleep(1.2)
                seen.answers[moment] = self.once("look").text
                seen.did(moment + "-look")
                seen.answers[moment + " act"] = self.once("open", app="Files").text
            seen.did(moment)
        self.model.say("I have no access any more.")
        raise Lost("the person never wrote here again")
