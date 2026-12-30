"""The same composition on Sway, as a control for engine.py. Run by ./ime inside its sandbox."""
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

if __file__ != "/fixture/ime.py" or not __debug__ or Path.cwd()!=Path("/work"):
    sys.exit("use ./ime")
sys.path.insert(0,"/fixture")
import traceback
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
    run("wtype", "-d", "65", "-s", "250", *[item for k in keys for item in ("-k", k)])


def events(fd):
    # Only synthetic inputs; never write a raw debug stream to a file.
    size = os.fstat(fd).st_size
    require(size <= 8 << 20, "excessive debug output")
    return os.pread(fd, size, 0).decode(errors="replace").replace("@", "#")


def edges(trace, iface):
    return re.findall(iface+r"#\d+\.key\([^)]*, ([01])\)",trace)

def check_box(app):
    assert not any(Path(p).exists() for p in ['/dev/dri','/dev/input','/run/user','/sys/class'])
    assert not any(k in os.environ for k in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','WAYLAND_SOCKET'])
    assert os.environ['DBUS_SESSION_BUS_ADDRESS'].startswith('unix:')
    assert all(line.split(':')[0].strip()=='lo' for line in Path('/proc/net/dev').read_text().splitlines()[2:])
    mounts=Path('/proc/self/mountinfo').read_text().splitlines()
    for target in ['/work','/tmp']:
        assert ' - tmpfs ' in next(line for line in mounts if line.split()[4]==target)
    print("isolation_checked=true")
    linked=run('readelf','-d',app)
    assert re.search(r'\(NEEDED\).*?\[libwgpu_native\.so\]',linked)
    assert re.search(r'\(R(?:UN)?PATH\).*?\[/home/drsh4dow/\.cache/tmp/opencode/p166-build/176/lib(?:\]|:)',linked)
    print('isolated_start=true linkage=true')

def image():
    return sp.check_output(['grim','-t','ppm','-'],timeout=4,stderr=sp.DEVNULL)

def field(frame):
    # Only the rows of the search field. Fcitx shows its mode below them.
    head, body = frame.split(b"\n255\n", 1)
    row = int(head.split()[1]) * 3
    return body[36 * row:66 * row]

def attempt(app, launch, engine, case):
    grab_iface="zwp_input_method_keyboard_grab_v2"
    vk="zwp_virtual_keyboard_v1"
    child, trace = launch([app])
    def attached():
        if child.poll() is not None:
            print("premature_exit=",child.returncode)
            raise RuntimeError
        return ".attach(wl_buffer" in trace() and re.search(r"wl_keyboard#\d+\.enter\(",trace())
    until(attached,"first Settings buffer and focus")
    client = Settings(trace())
    mapped = Path(f"/proc/{child.pid}/maps").read_text()
    require("/p166-build/176/lib/libwgpu_native.so" in mapped,"wrong mapped library")
    type_keys("Tab")
    until(lambda:edges(trace(),"wl_keyboard")==["1","0"],"Tab delivery")
    print("focused=true mapped_library=true Tab=true")
    if "zwp_text_input_manager_v3" not in advertised(trace()):
        print("BLOCKED: no text-input-v3 on Sway")
        return 77
    active = rf"(?s)(zwp_text_input_v3#\d+)\.enter\({client.surface}\).*?\1\.enable\(\).*?\1\.set_cursor_rectangle\([^)]*\).*?\1\.commit\(\)"
    until(lambda: re.search(active, trace()), "Settings enable, cursor and commit")
    ti = find(trace(), active)[1]
    until(lambda: ".activate()" in engine() and ".grab_keyboard(" in engine(), "Fcitx activation and grab")
    run("fcitx5-remote", "-s", "hangul")
    until(lambda: run("fcitx5-remote", "-n") == "hangul", "Hangul")
    empty = field(image())
    start, grab = len(trace()), len(engine())
    run("wtype", "-d", "65", "-s", "250", "gks")
    if not re.search(r"zwp_input_method_keyboard_grab_v2#\d+\.key\(", engine()[grab:]):
        print("BLOCKED: virtual typing did not reach the input method grab")
        return 77
    until(lambda: re.search(rf'{ti}\.preedit_string\("한".*?{ti}\.done\(',
                            trace()[start:], re.S), "Hangul preedit")
    popup = len(engine())
    type_keys("F9")
    role = r"\.get_input_popup_surface\(new id zwp_input_popup_surface_v2#\d+, (wl_surface#\d+)\)"
    until(lambda:re.search(role,engine()),"candidate popup role")
    surface=find(engine(),role)[1]
    painted=rf"{surface}\.attach\(wl_buffer.*?{surface}\.commit\(\)"
    until(lambda:re.search(painted,engine()[popup:],re.S),"candidate popup")
    time.sleep(.16)
    page=image()
    second=len(engine())
    type_keys("Down")
    until(lambda:re.search(painted,engine()[second:],re.S),"second page")
    until(lambda:image()!=page,"changed screen")
    require(edges(engine()[grab:],grab_iface)==["1","0"]*5,"missing composition keys")
    print("preedit=true popup=true page_changed=true grab_pairs=5")
    require(f"{ti}.commit_string(" not in trace()[start:], "committed before acceptance")
    before, key_start = len(trace()), len(engine())
    expected = None if case == "cancel" else "恨"
    if expected:
        if case == "hold":
            run("wtype", "-s", "250", "-P", "Return", "-s", "1400", "-p", "Return")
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
            wanted = rf'{ti}\.preedit_string\("{reading}",.*?{ti}\.done\(' if reading else rf'{ti}\.done\('
            until(lambda: re.search(wanted, trace()[pos:], re.S), "erase preedit")
    until(lambda: f"{client.surface}.attach(wl_buffer" in trace()[before:], "field repaint")
    if not expected:
        # The caret blinks, so wait for the same phase.
        until(lambda: field(image()) == empty, "cancelled text off the screen")
        print("cancelled_text_gone=true")
    segment = trace()[start:]
    composition(ti, segment, expected)
    ime_control(ti, segment, expected)
    time.sleep(.2)
    fresh = {"fresh":1,"duplicate":2}.get(case,0)
    split, injected = len(trace()), len(engine())
    for i in range(fresh):
        type_keys("Return")
        until(lambda:edges(trace()[split:],"wl_keyboard")==["1","0"]*(i+1),"fresh Enter pair")
    time.sleep(.2)
    require(child.poll() is None,"premature close")
    last_engine=engine()
    close=len(trace())
    run("swaymsg", f'[pid={child.pid} title="^Settings$"] kill')
    receipt=child.wait(timeout=5)
    final=trace()
    until_close=final[:close]
    early=edges(final[start:split],"wl_keyboard").count("1")
    extra=edges(final[split:],"wl_keyboard")
    accepted=edges(engine()[key_start:injected],grab_iface)
    forwarded=edges(engine()[key_start:injected],vk)
    print(case,"receipt=",receipt,"early_down=",early,"grab=",accepted.count("1"),accepted.count("0"),
          "vk=",forwarded.count("1"),forwarded.count("0"),"fresh_down=",extra.count("1"))
    require(client.top+".close(" in final[close:],"no requested close")
    require(receipt == {"cancel":40,"commit":41,"hold":41,"fresh":42,"duplicate":55}[case],"receiver mismatch")
    require(not early and extra==["1","0"]*fresh,"unexpected Settings keys")
    require(accepted==["1","0"]*(3 if case=="cancel" else 1),"wrong grab count")
    require(edges(last_engine[injected:],grab_iface)==["1","0"]*fresh,"wrong fresh grab")
    require(edges(last_engine[injected:],vk)==["1","0"]*fresh,"wrong fresh forwarding")
    composition(ti,until_close[start:],expected)
    print(f"PASS {case} receipt={receipt}")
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
        children.append(sp.Popen(["wtype","-s","52000"],stdout=sp.DEVNULL,stderr=sp.DEVNULL))
        time.sleep(.35)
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
    try:
        check_box(sys.argv[1])
        sys.exit(main(*sys.argv[1:]))
    except Exception as e:
        location=traceback.extract_tb(e.__traceback__)[-1]
        print("failure=",type(e).__name__,"source=",Path(location.filename).name,"line=",location.lineno)
        if isinstance(e,AssertionError) and re.fullmatch(r"[A-Za-z0-9 :._-]{1,100}",str(e)):
            print("reason=",str(e))
        sys.exit(1)
