"""The walk through Files and Settings for tools/screen-reader-apps."""
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).parent))
from atspi import check, find, focused, heard, listen, note, outside, problems, program, pump, turn_on, until, walk

out, run = Path("/tmp/out"), Path("/tmp/run")


def step(name, said):
    heard.append(f"-- {said}")
    with (run / "ask").open("w") as f:
        f.write(name + "\n")
    with (run / "go").open() as f:
        f.read()
    pump(0.6)


def at_rest():
    """What Files costs in 4 s in which nothing happens: ticks of the processor, wakeups, and its memory in kB."""
    before = outside(run, "usage")
    pump(4)
    after = outside(run, "usage")
    return after[0] - before[0], after[1] - before[1], after[2]


def main():
    step("files", "Files starts, and there is no reader yet")
    pump(4)
    alone = at_rest()
    _, switch = turn_on("unix:path=/tmp/run/bus")
    pump(0.5)
    check(program("Files") is None, "Files is on the accessibility bus although no reader is on")
    switch(True)
    check(until(program) is not None, "the shell is not told")
    listen()
    pump(2)
    heard_by = at_rest()
    (out / "costs.txt").write_text("".join(f"Files, 4 s at rest, {who}: {ticks} ticks, {wakes} wakeups, {memory} kB\n" for who, (ticks, wakes, memory) in (("no reader", alone), ("a reader", heard_by))))
    check(heard_by[1] <= alone[1] + 2, f"a reader wakes Files {heard_by[1]} times in 4 s, and without one it wakes {alone[1]} times")
    check(until(lambda: program("Files") and find("button", "Downloads", app="Files"), 30), "Files is not told")
    pump(1)
    note("Files, home", "Files")
    window = program("Files").children[0]
    check("active" in window.states, "the window of Files doesn't say that it is active")
    f = focused("Files")
    check(f is not None and f.name, "the keyboard is on something without a name")
    downloads = find("button", "Downloads", app="Files")
    heard.append("-- the reader presses Downloads")
    check(downloads.press(), "Downloads can't be pressed")
    invoice = lambda: next((c for _, c in program("Files").walk() if "Invoice" in c.name), None)
    if not until(invoice, 3):
        downloads.press()
    check(until(invoice, 6) is not None, "a press on Downloads didn't open it")
    note("Files, Downloads", "Files")
    check(program("Files").children[0].name == "Downloads", f"the window is called {program('Files').children[0].name}")
    step("down", "presses Down twice")
    f = focused("Files")
    check(f is not None and f.role == "list item" and f.name in ("Invoice.pdf", "Concert.flac", "Scans", "Outline.odt") and "selected" in f.states, f"after Down the focus is on {f and (f.role, f.name)}")
    step("search", "Ctrl+F, types inv")
    f = focused("Files")
    check(f is not None and f.role == "entry" and str(f.call("Text", "GetText", -1 + 1, -1, signature="ii")) == "inv", f"the search is {f and (f.role, f.name)}")
    note("Files, search", "Files")
    step("lock", "locks the screen")
    check(until(lambda: program("Files") is None, 4), "Files is told while the screen is locked")
    check([c.name for c in program().children] == ["Locked"], "more than the lock is told")
    step("unlock", "types the password")
    check(until(lambda: program("Files"), 8), "Files doesn't come back after the lock")
    at = len(heard)
    step("settings", "finds Settings in the launcher, and it starts")
    check(until(lambda: program("Settings") and find("button", "Appearance", app="Settings"), 30), "Settings is not told")
    check(any("Deactivate" in line and "Downloads" in line for line in heard[at:]), "Files doesn't say that the launcher took the keyboard")
    pump(1.5)
    note("Settings, first page", "Settings")
    step("tab", "presses Tab twice")
    check(focused("Settings") is not None, "Tab leads nowhere")
    pages = ["Appearance", "Displays", "Sound", "Power", "Keyboard", "Touchpad", "Terminal", "Default apps", "Desktop control", "Wi-Fi", "Bluetooth"]
    seen = 0
    for name in pages:
        entry = next((c for _, c in program("Settings").walk() if c.name == name and "Action" in c.offers), None)
        if entry is None:
            continue
        seen += 1
        heard.append(f"-- the reader presses {name}")
        check(entry.press(), f"{name} can't be pressed")
        pump(0.7)
        note(f"Settings, {name}", "Settings")
        check("selected" in entry.states, f"{name} doesn't say that it is open")
        check(program("Settings").children[0].name == f"Settings, {name}", f"the window doesn't say that {name} is open")
    check(seen >= 8, f"only {seen} pages were found")
    entry = next((c for _, c in program("Settings").walk() if c.name == "Appearance" and "Action" in c.offers), None)
    if entry:
        entry.press()
        pump(0.7)
    toggle = next((c for _, c in program("Settings").walk() if c.role == "switch" and "enabled" in c.states), None)
    check(toggle is not None, "Appearance has no switch")
    if toggle:
        before = "checked" in toggle.states
        heard.append(f"-- the reader presses {toggle.name}")
        toggle.press()
        check(until(lambda: ("checked" in toggle.states) != before, 4) is not None, f"{toggle.name} doesn't change")
    step("close", "closes Settings")
    check(until(lambda: program("Settings") is None, 6), "a closed window is still told")


try:
    main()
except Exception as error:  # noqa: BLE001  whatever it is belongs in the verdict
    trace = error.__traceback__
    while trace.tb_next and trace.tb_next.tb_frame.f_code.co_filename == __file__:
        trace = trace.tb_next
    problems.append(f"{type(error).__name__}: {error} at line {trace.tb_lineno}")
(out / "heard.txt").write_text("\n".join(heard) + "\n")
(out / "walk.txt").write_text("\n".join(walk) + "\n")
(out / "verdict").write_text("".join(p + "\n" for p in problems) or "passed\n")
try:
    fd = os.open(run / "ask", os.O_WRONLY | os.O_NONBLOCK)
    os.write(fd, b"done\n")
except OSError:
    pass
time.sleep(1)
