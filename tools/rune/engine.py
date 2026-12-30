"""Compose with real Fcitx on Platelet. Run by ./engine inside its sandbox."""
from pathlib import Path
import re
import subprocess
import sys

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
RECEIPTS = {"refocus": 40, "cancel": 40, "commit": 41, "hold": 41, "fresh": 42, "duplicate": 55}
FRESH = {"fresh": 1, "duplicate": 2}
RETURN, BACKSPACE = 28, 14


def script(case, scale):
    size = {"100": "900x640", "150": "1350x960", "200": "1800x1280"}[scale]
    if case == "refocus":
        return "\n".join([f"monitor DP-1 {size}@60 scale={scale}", "limit 45s", "start /fixture/settings.sh",
                          "until DP-1.windows = 1", "wait 1s", "key Tab", "wait 300ms",
                          "start env VK_DRIVER_FILES=/usr/lib/chromium/vk_swiftshader_icd.json /fixture-bin/settings || true",
                          "until DP-1.windows = 2", "wait 1s", "key Super+Shift+Q", "until DP-1.windows = 1",
                          "wait 500ms", "key Super+Shift+Q", "until programs.running = 0", ""])
    keys = ["Tab", "G", "K", "S"]
    keys += ["BackSpace"] * 3 if case == "cancel" else ["F9", "Down"]
    lines = [f"monitor DP-1 {size}@60 scale={scale}", "limit 45s", "wait 2s", "start /fixture/settings.sh",
             "until DP-1.windows = 1", "wait 1s"]
    for key in keys:
        lines += [f"key {key}", "wait 300ms"]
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
    for name in ("engine", "cache", "data"):
        Path(name).mkdir(mode=0o700)
    (config / "profile").write_text(PROFILE)
    (config / "config").write_text("[Behavior]\nActiveByDefault=True\n")
    Path("script").write_text(script(case, scale))
    done = subprocess.run(["/fixture-bin/platelet", "--headless", "/work/script", "--gpu", "none", "--pixels"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    read = lambda name: Path(name).read_text(errors="replace").replace("@", "#") if Path(name).exists() else ""
    app, engine = read("trace"), read("engine.log")
    try:
        check(case, done, app, engine)
    except Exception:
        print(done.stdout[-2500:])
        wanted = r".*(?:zwp_|wl_keyboard#\d+\.(?:key|enter|leave)|display#1\.error).*"
        for name, text in (("engine", engine), ("settings", app)):
            print(f"--- {name}\n" + "\n".join(re.findall(wanted, text)[-70:]))
        print("--- engine tail\n" + engine[-800:])
        raise


def check(case, done, app, engine):
    private = {"zwp_input_method_manager_v2", "zwp_virtual_keyboard_manager_v1"}
    require(private <= advertised(engine), "engine lacks its managers")
    require("zwp_text_input_manager_v3" in advertised(app) and not private & advertised(app),
            "wrong managers for an ordinary app")
    require(done.returncode == 0, f"script exit {done.returncode}")
    require("error(" not in "".join(re.findall(r"wl_display#1\.\w+\(", app + engine)), "protocol error")
    client = Settings(app)
    ti = find(app, r"\.get_text_input\(new id (zwp_text_input_v3#\d+)")[1]
    if case == "refocus":
        states = re.findall(rf"{ti}\.(enter|leave|enable)\(", app)
        require(states[:5] == ["enter", "enable", "leave", "enter", "enable"], f"field states {states}")
        require(int(Path("receipt").read_text()) == RECEIPTS[case], "wrong Settings receipt")
        print("PASS refocus")
        return
    require(len(re.findall(rf"{ti}\.enable\(\)", app)) == 1, "one field must be enabled once")
    expected = None if case == "cancel" else "恨"
    segment = app[app.index(f"{ti}.enable()"):app.index(client.top + ".close(")]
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
