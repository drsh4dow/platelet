"""Check Settings' own header, password field and focus edge on a private headless Platelet. SETTINGS needs frame_probe.py.

Usage: frame.py PLATELET SETTINGS ICD
"""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

from observe import Settings, find, require

FLOATING = "active=true tiled=false maximized=false fullscreen=false"


def in_order(trace, *patterns):
    at = 0
    for pattern in patterns:
        hit = re.search(pattern, trace[at:])
        require(hit, f"missing or out of order: {pattern}")
        at += hit.end()


def requests(client):
    gestures = client.gestures()
    require([name for name, _ in gestures] == ["resize", "move"], f"wrong gestures: {gestures}")
    size = find(client.trace[gestures[0][1]:], rf"{client.top}\.configure\((\d+), (\d+),")
    in_order(client.trace,
             rf"{client.top}\.resize\({client.seat}, \d+, 10\)", rf"{client.top}\.configure\(500, 400,",
             rf"{client.top}\.move\(", rf"{client.top}\.set_maximized\(\)",
             rf"{client.top}\.set_minimized\(\)", rf"{client.top}\.set_maximized\(\)")
    require(size, "no size while resizing")
    for request, count in (("set_minimized", 1), ("set_maximized", 2)):
        require(len(re.findall(rf"{client.top}\.{request}\(\)", client.trace)) == count, f"wrong count of {request}")


def private(client):
    trace = client.trace
    text = find(trace, r"\.get_text_input\(new id (zwp_text_input_v3#\d+)").group(1)
    # Hidden text and sensitive data, as a password.
    in_order(trace, rf"{text}\.enable\(\)", rf"{text}\.set_content_type\(192, 8\)", rf"{text}\.commit\(\)")
    require(len(re.findall(rf"{text}\.set_content_type\(", trace)) == 1, "content type sent again")


def pictures(root):
    def colors(name):
        with Image.open(root / f"{name}.png") as frame:
            # The window after the resize and the move. The background has test colors of its own.
            window = frame.convert("RGB").crop((200, 160, 700, 560))
            return dict((color, count) for count, color in window.getcolors(1 << 20))

    edge, thumb = (255, 0, 255), (0, 255, 0)
    # One 80 by 30 sign has a perimeter of 216 pixels.
    require(150 <= colors("focus").get(edge, 0) <= 220, f"focus edge: {colors('focus').get(edge, 0)} pixels")
    require(colors("focus").get(thumb, 0) > 60, "no scrollbar")
    require(colors("password").get(edge, 0) > 400, "no edge around the password field")


def main(platelet, app, icd):
    root = Path(tempfile.mkdtemp(prefix="frame.", dir=os.environ["TMPDIR"]))
    print(root, flush=True)
    (root / "settings").symlink_to(Path(app).resolve(strict=True))
    script = root / "script"
    here = Path(__file__)
    script.write_text(here.with_name("frame.txt").read_text().replace("@CASE@", str(root)).replace("@ICD@", icd))
    env = dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", HOME=str(root), XDG_RUNTIME_DIR=str(root), TMPDIR=str(root))
    with (root / "log").open("w") as log:
        status = subprocess.run(["timeout", "-k", "3s", "60s", Path(platelet).resolve(strict=True), "--headless", script,
                                 "--gpu", "intel"], cwd=root, env=env, stdout=log, stderr=log).returncode
    require(status == 0, f"headless script exited {status}; see {root}/log")
    client = Settings((root / "trace").read_text(errors="replace"))
    client.seat = find(client.trace, r"(wl_seat#\d+)\.get_pointer").group(1)
    requests(client)
    private(client)
    in_order(client.trace,
             rf'set_title\("TRIAL state {FLOATING}', r'set_title\("TRIAL state active=true tiled=true', rf'set_title\("TRIAL state {FLOATING}',
             r'set_title\("TRIAL password=true preedit=false', r'set_title\("TRIAL state active=false')
    pictures(root)
    print("PASS: resize, move, maximize, minimize, window state, private field, focus edge, scrollbar")


if __name__ == "__main__":
    main(*sys.argv[1:])
