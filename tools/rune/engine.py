"""Compose with real Fcitx on Platelet. Run by ./engine inside its sandbox."""
from pathlib import Path
import os
import re
import signal
import subprocess
import sys
import time

if __file__ != "/fixture/engine.py" or not __debug__ or Path.cwd() != Path("/work"):
    sys.exit("use ./engine")
sys.path.insert(0, "/fixture")
from controls import ime_control
from observe import Settings, advertised, composition, find, require

PROFILE = """[Groups/0]
Name=Default
Default Layout=us
DefaultIM=hangul

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=hangul
Layout=

[GroupOrder]
0=Default
"""
# What probe.py makes Settings return: 40 for an empty field, 41 for one with the composed text, set once.
# Without an engine the letters themselves are in the field: 52.
RECEIPTS = {"refocus": 41, "killed": 41, "absent": 52, "own": 52, "later": 41, "cancel": 40, "commit": 41, "hold": 41, "fresh": 41, "duplicate": 41}
# No engine composes here: none is installed, or the person had started one before Platelet.
PLAIN = ("absent", "own")
FRESH = {"fresh": 1, "duplicate": 2}
RETURN, BACKSPACE = 28, 14


def press(*keys):
    return [line for key in keys for line in (f"key {key}", "wait 300ms")]


def script(case, scale):
    size = {"100": "900x640", "150": "1350x960", "200": "1800x1280"}[scale]
    if case == "refocus":
        return "\n".join([f"monitor DP-1 {size}@60 scale={scale}", "limit 45s", "start /fixture/settings.sh",
                          "until DP-1.windows = 1", "wait 1s", "key Ctrl+F", "wait 300ms",
                          "start env VK_DRIVER_FILES=/usr/lib/chromium/vk_swiftshader_icd.json LD_LIBRARY_PATH=/fixture-bin /fixture-bin/settings || true",
                          "until DP-1.windows = 2", "wait 1s", "key Super+Shift+Q", "until DP-1.windows = 1",
                          "wait 500ms", *press("G", "K", "S", "F9", "Down", "Return"),
                          "key Super+Shift+Q", "until programs.running = 0", ""])
    keys = ["Ctrl+F", "G", "K", "S"]
    keys += ["BackSpace"] * 3 if case == "cancel" else ["F9", "Down"]
    lines = [f"monitor DP-1 {size}@60 scale={scale}", "limit 45s", "wait 2s", "start /fixture/settings.sh",
             "until DP-1.windows = 1", "wait 1s"]
    if case == "later":
        lines += ["wait 2s"]
    if case == "killed":
        # kill_while_composing answers the first letters. The second ones are for the next engine.
        lines += press("Ctrl+F", "G", "K", "S") + ["wait 3s"]
        keys = keys[1:]
    lines += press(*keys)
    if case == "hold":
        lines += ["press Return", "wait 1400ms", "release Return", "wait 300ms"]
    elif case != "cancel":
        lines += ["key Return", "wait 300ms"]
    for _ in range(FRESH.get(case, 0)):
        lines += ["key Return", "wait 300ms"]
    return "\n".join(lines + ["key Super+Shift+Q", "until programs.running = 0", ""])


def keys(trace, interface):
    """Every key edge as (code, state), in order."""
    return [(int(c), int(s)) for c, s in
            re.findall(interface + r"#\d+\.key\((?:\d+, )?\d+, (\d+), ([01])\)", trace)]


def main(case, scale):
    config = Path("config/fcitx5")
    config.mkdir(parents=True)
    Path("bus").write_text(os.environ["DBUS_SESSION_BUS_ADDRESS"])
    for name in ("engine", "cache", "data"):
        Path(name).mkdir(mode=0o700)
    (config / "profile").write_text(PROFILE)
    (config / "config").write_text("[Behavior]\nActiveByDefault=True\n")
    Path("script").write_text(script(case, scale))
    # Its own output goes to a file, so that nothing waits for a reader.
    person = own_engine() if case == "own" else None
    while person and not re.search(r"org\.fcitx\.Fcitx5 \S* ?:1", Path("own.log").read_text(errors="replace")):
        require(person.poll() is None, "the person's own engine did not start")
        time.sleep(0.01)
    with open("platelet.log", "w") as log:
        running = subprocess.Popen(["/fixture-bin/platelet", "--headless", "/work/script", "--gpu", "none", "--pixels", "--engine"],
                                   stdout=log, stderr=subprocess.STDOUT)
        if case == "killed":
            kill_while_composing(running)
        if case == "later":
            while running.poll() is None and not Path("trace").exists():
                time.sleep(0.01)
            # Even one that is told to replace leaves the engine of the session alone.
            require(own_engine("-r").wait(10) == 0, "the person's own engine did not step back")
        running.wait()
    read = lambda name: Path(name).read_text(errors="replace").replace("@", "#") if Path(name).exists() else ""
    app, engines = read("trace"), [read(p) for p in sorted(Path().glob("engine.*.log"))]
    engine = engines[-1] if engines else ""
    try:
        require(len(engines) == {"absent": 0, "killed": 2}.get(case, 1), f"{len(engines)} engines started")
        left = subprocess.run(["/usr/bin/pgrep", "-x", "fcitx5"], stdout=subprocess.PIPE, text=True).stdout.split()
        require(left == ([str(person.pid)] if person else []), f"engines after the session: {left}")
        check(case, running.returncode, app, engine)
    except Exception:
        print(read("platelet.log")[-2500:])
        wanted = r".*(?:zwp_|wl_keyboard#\d+\.(?:key|enter|leave)|display#1\.error).*"
        for name, text in (("engine", engine), ("settings", app)):
            print(f"--- {name}\n" + "\n".join(re.findall(wanted, text)[-70:]))
        print("--- engine tail\n" + engine[-800:])
        raise


def own_engine(*options):
    """One that the person's own autostart runs, on the same bus."""
    env = {"PATH": "/usr/bin", "HOME": "/work", "LANG": "C.UTF-8", "XDG_RUNTIME_DIR": "/work/engine", "XDG_CONFIG_HOME": "/work/config",
           "DBUS_SESSION_BUS_ADDRESS": os.environ["DBUS_SESSION_BUS_ADDRESS"]}
    with open("own.log", "w") as log:
        process = subprocess.Popen(["/usr/bin/fcitx5", *options], env=env, stdout=log, stderr=subprocess.STDOUT)
    return process


def kill_while_composing(platelet):
    """Kills the first engine once Settings shows its text. Nothing else in this sandbox has that number."""
    while platelet.poll() is None:
        if Path("trace").exists() and '.preedit_string("한"' in Path("trace").read_text(errors="replace"):
            os.kill(int(Path("engines").read_text()), signal.SIGKILL)
            return
        time.sleep(0.01)


def plain(case, app):
    """What Settings gets without an engine: every key, and no composition."""
    require(not re.search(r"\.(preedit_string|commit_string)\(", app), "composition without an engine")
    typed = [code for code, state in keys(app, "wl_keyboard") if state]
    require([code for code in typed if code in (34, 37, 31, RETURN)] == [34, 37, 31, RETURN], f"Settings got {typed}")
    receipt = int(Path("receipt").read_text())
    require(receipt == RECEIPTS[case], f"Settings receipt {receipt}")
    print(f"PASS {case} receipt={receipt}")


def check(case, status, app, engine):
    require(status == 0, f"script exit {status}")
    if case in PLAIN:
        return plain(case, app)
    private = {"zwp_input_method_manager_v2", "zwp_virtual_keyboard_manager_v1"}
    require(private <= advertised(engine), "engine lacks its managers")
    require("zwp_text_input_manager_v3" in advertised(app) and not private & advertised(app),
            "wrong managers for an ordinary app")
    require("error(" not in "".join(re.findall(r"wl_display#1\.\w+\(", app + engine)), "protocol error")
    client = Settings(app)
    ti = find(app, r"\.get_text_input\(new id (zwp_text_input_v3#\d+)")[1]
    if case == "refocus":
        states = re.findall(rf"{ti}\.(enter|leave|enable)\(", app)
        require(states[:5] == ["enter", "enable", "leave", "enter", "enable"], f"field states {states}")
        # The same engine composes in the field that got the keyboard back.
        segment = app[app.rindex(f"{ti}.enable()"):app.index(client.top + ".close(")]
        composition(ti, segment, "恨")
        ime_control(ti, segment, "恨")
        require(engine.count(".activate(") > 1, "the engine heard of one field only")
        require(int(Path("receipt").read_text()) == RECEIPTS[case], "wrong Settings receipt")
        print("PASS refocus")
        return
    require(len(re.findall(rf"{ti}\.enable\(\)", app)) == 1, "one field must be enabled once")
    expected = None if case == "cancel" else "恨"
    segment = app[app.index(f"{ti}.enable()"):app.index(client.top + ".close(")]
    if case == "killed":
        # Losing the engine takes its text off the field. The rest is as if it had never composed.
        lost = find(segment, rf'{ti}\.preedit_string\("", 0, 0\)\n.*{ti}\.done\(')
        require('.preedit_string("한"' in segment[:lost.start()] and ".commit_string(" not in segment[:lost.end()], "wrong end of the lost text")
        segment = segment[lost.end():]
    composition(ti, segment, expected)
    ime_control(ti, segment, expected)
    require('.preedit_string("한"' in segment, "no Hangul preedit")
    grabbed = keys(engine, "zwp_input_method_keyboard_grab_v2")
    returned = keys(engine, "zwp_virtual_keyboard_v1")
    typed = keys(app, "wl_keyboard")
    fresh = FRESH.get(case, 0)
    pairs = lambda code, n: [(code, 1), (code, 0)] * n
    only = lambda edges, code: [e for e in edges if e[0] == code]
    require(only(typed, RETURN) == pairs(RETURN, fresh), f"Settings got Return as {only(typed, RETURN)}")
    # Fcitx also returns the release of the accepting Return. Platelet has to drop it.
    # It repeats a held one by itself, and those presses have to be dropped as well.
    pressed = returned.count((RETURN, 1))
    require(pressed > 1 if case == "hold" else pressed == fresh, f"engine returned {pressed} presses of Return")
    require(only(grabbed, RETURN) == pairs(RETURN, fresh + (expected is not None)), "wrong grabbed Return")
    require(not [e for e in typed if e[0] in (34, 37, 31, 67, 108, BACKSPACE)], "a composition key leaked")
    if expected:
        role = r"\.get_input_popup_surface\(new id (zwp_input_popup_surface_v2#\d+), (wl_surface#\d+)\)"
        popup, surface = find(engine, role).groups()
        find(engine, rf"{surface}\.attach\(wl_buffer[^)]*\)")
        find(engine, rf"{surface}\.enter\(")
        print("candidate rectangle", find(engine, rf"{popup}\.text_input_rectangle\(([^)]*)\)")[1])
    receipt = int(Path("receipt").read_text())
    require(receipt == RECEIPTS[case], f"Settings receipt {receipt}")
    print(f"PASS {case} receipt={receipt} grabbed={len(grabbed)} returned={len(returned)} typed={len(typed)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
