"""Sway control only. The Platelet trial also needs physical input above its grab."""
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

from controls import ime_control
from observe import Settings, advertised, composition, find, require


def run(*args):
    return sp.run(args, capture_output=True, check=True, timeout=5, text=True).stdout.strip()


def until(condition, description):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.05)
    raise AssertionError(f"timeout: {description}")


def type_keys(*keys):
    run("wtype", "-d", "65", *[item for k in keys for item in ("-k", k)])


def events(fd):
    # Only synthetic inputs; never write a raw debug stream to a file.
    size = os.fstat(fd).st_size
    require(size <= 8 << 20, "excessive debug output")
    return os.pread(fd, size, 0).decode(errors="replace").replace("@", "#")


def attempt(app, launch, engine, case):
    child, trace = launch([app])
    until(lambda: ".attach(wl_buffer" in trace(), "first Settings buffer")
    type_keys("Tab")
    until(lambda: re.search(r"wl_keyboard#\d+\.enter\(", trace()), "Settings keyboard focus")
    client = Settings(trace())
    if "zwp_text_input_manager_v3" not in advertised(trace()):
        print("BLOCKED: no text-input-v3 on Sway")
        return 77
    active = rf"(?s)(zwp_text_input_v3#\d+)\.enter\({client.surface}\).*?\1\.enable\(\).*?\1\.set_cursor_rectangle\([^)]*\).*?\1\.commit\(\)"
    until(lambda: re.search(active, trace()), "Settings enable, cursor and commit")
    ti = find(trace(), active)[1]
    until(lambda: ".activate()" in engine() and ".grab_keyboard(" in engine(), "Fcitx activation and grab")
    run("fcitx5-remote", "-s", "hangul")
    until(lambda: run("fcitx5-remote", "-n") == "hangul", "Hangul")
    start, grab = len(trace()), len(engine())
    run("wtype", "-d", "65", "gks")
    if not re.search(r"zwp_input_method_keyboard_grab_v2#\d+\.key\(", engine()[grab:]):
        print("BLOCKED: virtual typing did not reach the input method grab")
        return 77
    until(lambda: re.search(rf'{ti}\.preedit_string\("한".*?{ti}\.done\(',
                            trace()[start:], re.S), "Hangul preedit")
    popup = len(engine())
    type_keys("F9")
    until(lambda: ".get_input_popup_surface(" in engine()
          and ".attach(wl_buffer" in engine()[popup:], "candidate popup")
    second = len(engine())
    type_keys("Down")
    until(lambda: ".attach(wl_buffer" in engine()[second:], "next candidate page")
    run("grim", f"{case}-candidate.png")
    require(f"{ti}.commit_string(" not in trace()[start:], "committed before acceptance")
    before, key_start = len(trace()), len(engine())
    expected = None if case == "cancel" else "恨"
    if expected:
        if case == "hold":
            run("wtype", "-P", "Return", "-s", "1400", "-p", "Return")
        else:
            type_keys("Return")
        # wtype assigns keycodes dynamically. Only this pair was injected.
        until(lambda: re.findall(r"zwp_input_method_keyboard_grab_v2#\d+\.key\([^)]*, ([01])\)",
                                 engine()[key_start:]) == ["1", "0"], "one physical-style acceptance")
        until(lambda: re.search(rf'{ti}\.commit_string\("恨"\).*?{ti}\.done\(',
                                trace()[before:], re.S), "Hanja commit")
    else:
        for reading in ("하", "ㅎ", ""):
            pos = len(trace())
            type_keys("BackSpace")
            payload = f'"{reading}"' if reading else '(?:""|nil|null|\\(null\\))'
            until(lambda: re.search(rf'{ti}\.preedit_string\({payload},.*?{ti}\.done\(',
                                    trace()[pos:], re.S), "erase preedit")
    until(lambda: f"{client.surface}.attach(wl_buffer" in trace()[before:], "field repaint")
    segment = trace()[start:]
    composition(ti, segment, expected)
    ime_control(ti, segment, expected)
    early = re.findall(r"wl_keyboard#\d+\.key\([^)]*, 1\)", trace()[before:])
    if case in ("fresh", "duplicate"):
        for _ in range(2 if case == "duplicate" else 1):
            pos = len(trace())
            type_keys("Return")
            until(lambda: re.search(rf"{client.keyboard}\.key\([^)]*, 0\)",
                                    trace()[pos:]), "fresh Enter released at Settings")
    run("swaymsg", '[title="^Settings$"] kill')
    receipt = child.wait(timeout=5)
    print(f"{case}: receiver exit {receipt}, early keyboard presses {len(early)}", flush=True)
    require(receipt == {"cancel": 40, "commit": 41, "hold": 41, "fresh": 42, "duplicate": 55}[case],
            f"{case}: wrong Settings receiver outcome {receipt}")
    require(not early, "acceptance or cancellation leaked a key press to Settings")
    return 0


def main(app, case):
    root = Path.cwd()
    require(all(os.environ[k] == str(root) for k in ("HOME", "TMPDIR", "XDG_RUNTIME_DIR"))
            and os.environ["WLR_BACKENDS"] == "headless" and "WAYLAND_DISPLAY" not in os.environ
            and "SWAYSOCK" not in os.environ, "use the isolated ime wrapper")
    conf = root / ".config/fcitx5"
    conf.mkdir(parents=True)
    (conf / "profile").write_text("""[Groups/0]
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
""")
    (root / "config").write_text("xwayland disable\noutput * mode 900x640\n"
                                 "seat seat0 fallback true\ndefault_border none\n")
    children = []
    streams = []

    def launch(command):
        fd = os.memfd_create("rune-control")
        streams.append(fd)
        child = sp.Popen(command, stdout=fd, stderr=sp.STDOUT,
                         env=dict(os.environ, WAYLAND_DEBUG="client"))
        children.append(child)
        return child, lambda: events(fd)

    try:
        children.append(sp.Popen(["sway", "-c", str(root / "config")],
                                 stdout=sp.DEVNULL, stderr=sp.DEVNULL))
        until(lambda: any(root.glob("sway-ipc.*.sock")) and any(
            p.is_socket() for p in root.glob("wayland-*")), "private Sway")
        os.environ["SWAYSOCK"] = str(next(root.glob("sway-ipc.*.sock")))
        os.environ["WAYLAND_DISPLAY"] = next(p.name for p in root.glob("wayland-*") if p.is_socket())
        _, engine = launch(["fcitx5", "-D", "--disable=all",
                            "--enable=keyboard,wayland,waylandim,dbus,classicui,hangul"])
        until(lambda: '"xdg_wm_base"' in engine(), "Fcitx Wayland connection")
        if "zwp_input_method_manager_v2" not in advertised(engine()):
            print("BLOCKED: no input-method-v2 advertised to Fcitx on Sway")
            return 77
        return attempt(app, launch, engine, case)
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=2)
                except sp.TimeoutExpired:
                    child.kill()
                    child.wait()
        for fd in streams:
            os.close(fd)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
