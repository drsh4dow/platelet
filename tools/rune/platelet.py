"""Run the three-output script on a private headless Platelet display."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile
import threading

from PIL import Image, ImageChops

from controls import window_controls
from observe import Settings, advertised, require


def pictures(root):
    def image(name, factor=1):
        with Image.open(root / f"{name}.png") as frame:
            require(frame.size == (600 * factor, 480 * factor), f"wrong mode: {name}")
            return frame.convert("RGB")

    def changed(before, after, box, what):
        diff = ImageChops.difference(before.crop(box), after.crop(box))
        require(diff.getbbox(), f"unchanged {what}")

    # Exclude the caret and pointer from the focus comparison.
    changed(image("rest"), image("focus"), (5, 42, 20, 66), "field focus border")
    for before, after, scale in [("fractional", "k", 1.5), ("double", "ke", 2), ("back", "key", 1)]:
        box = tuple(int((60 + v) * scale) for v in (22, 40, 78, 70))
        changed(image(before, scale), image(after, scale), box, f"field after {after}")
    changed(image("narrow"), image("key").crop((60, 60, 480, 380)),
            (12, 90, 200, 300), "filtered rows")
    results = (72, 150, 260, 360)
    changed(image("key"), image("empty"), results, "no-match result")
    diff = ImageChops.difference(image("key").crop(results), image("restored").crop(results))
    require(not diff.getbbox(), "BackSpace did not restore filtered rows")


def main(platelet, app):
    # Keep the compositor's generated AF_UNIX path short. It adds another
    # private directory to TMPDIR for the child display and HOME.
    base = Path(os.environ["TMPDIR"]).resolve(strict=True)
    root = Path(tempfile.mkdtemp(prefix="platelet.", dir=base / "evidence"))
    print(root, flush=True)
    require(re.fullmatch(r"[/a-zA-Z0-9_.-]+", str(root)), "unsafe script path")
    (root / "settings").symlink_to(Path(app).resolve(strict=True))
    script = root / "script"
    script.write_text(Path(__file__).with_name("platelet.txt").read_text().replace("@CASE@", str(root)))
    env = dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", HOME=str(root),
               XDG_RUNTIME_DIR=str(root), TMPDIR=str(base),
               VK_DRIVER_FILES="/usr/share/vulkan/icd.d/intel_icd.json")
    # A pipe keeps even transient key and text traffic off disk. Keep one
    # writer until the headless session exits so failed launches also reach EOF.
    pipe = root / "trace"
    os.mkfifo(pipe, 0o600)
    read_end = os.open(pipe, os.O_RDONLY | os.O_NONBLOCK)
    guard = os.open(pipe, os.O_WRONLY)
    os.set_blocking(read_end, True)
    stream = bytearray()

    def consume():
        with os.fdopen(read_end, "rb") as reader:
            stream.extend(reader.read((8 << 20) + 1))

    reader = threading.Thread(target=consume, daemon=True)
    reader.start()
    with (root / "log").open("w") as log:
        status = subprocess.run(["timeout", "-k", "3s", "60s", Path(platelet).resolve(strict=True),
                                 "--headless", script, "--gpu", "intel"],
                                cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    os.close(guard)
    reader.join(3)
    require(not reader.is_alive() and len(stream) <= 8 << 20, "unfinished or excessive Settings trace")
    require(stream, f"Settings did not launch; see {root}/log")
    trace = stream.decode(errors="replace")
    client = Settings(trace)
    globals_ = advertised(trace)
    require(not globals_.intersection({"zwp_input_method_manager_v2", "zwp_virtual_keyboard_manager_v1"}),
            "private engine manager exposed to ordinary Settings")
    missing = "zwp_text_input_manager_v3" not in globals_
    if missing:
        print("BLOCKED: text-input-v3 not advertised to Settings")
    require(status == 0, f"headless script exited {status}; see {root}/log")
    client.interactions()
    window_controls(client)
    pictures(root)
    print("Settings: 420x320 resize, title moves, field changes, integer scales 1 → 2 → 2 → 1")
    request = re.search(rf"\.get_fractional_scale\(new id (wp_fractional_scale_v1#\d+), {client.surface}\)",
                        client.trace)
    if not request:
        print("BLOCKED: no fractional-scale request for the Settings surface at 150%")
        return 77
    require(f"{request[1]}.preferred_scale(180)" in client.trace, "no 150% scale event")
    return 77 if missing else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
