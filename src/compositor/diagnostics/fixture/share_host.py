"""Independent preview host and sealed-image receiver. No desktop connection."""

import array
import fcntl
import os
import pathlib
import select
import shlex
import signal
import socket
import struct
import sys
import tempfile
import time

from PIL import Image, ImageChops

if not __debug__:
    raise RuntimeError("assertions required")


base = pathlib.Path(sys.argv[1]).resolve()
assert sys.argv[2] in ("stop", "cancel", "close", "stale")
private = tempfile.TemporaryDirectory(prefix="share-", dir=os.environ["TMPDIR"])
root = pathlib.Path(private.name).resolve()
os.mkfifo(root / "close")
trigger = os.open(root / "close", os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
client = pathlib.Path(__file__).resolve().with_name("share_client.py")


def launch(color):
    return "start " + shlex.join(["/usr/bin/python", str(client), color, str(root)])


script = root / "preview.txt"
script.write_text(
    "\n".join(
        [
            "monitor DP-1 1152x720@60",
            "limit 24s",
            launch("Blue"),
            "until apps.connected >= 1",
            launch("Red"),
            "until apps.connected >= 2",
            "until still",
            "wait 20s",
            "",
        ]
    )
)

home = root / "home"
home.mkdir(mode=0o700, exist_ok=True)


def pair(kind):
    return socket.socketpair(
        socket.AF_UNIX, kind | socket.SOCK_NONBLOCK | socket.SOCK_CLOEXEC
    )


host, guest = pair(socket.SOCK_STREAM)
control, requests = pair(socket.SOCK_SEQPACKET)
images, sink = pair(socket.SOCK_SEQPACKET)
child = os.fork()
if not child:
    os.setsid()
    # Duplicate above the destination range, regardless of inherited fds.
    sources = [
        fcntl.fcntl(sock, fcntl.F_DUPFD_CLOEXEC, 6) for sock in (guest, requests, sink)
    ]
    for target, fd in enumerate(sources, 3):
        os.dup2(fd, target, inheritable=True)
    args = [
        str(base / "diagnostics"),
        "--preview",
        str(script),
        "--shell",
        str(base / "shell"),
        "--share-window",
        "17",
    ]
    os.execve(
        args[0],
        args,
        dict(
            PATH="/usr/bin",
            HOME=str(home),
            LANG="C.UTF-8",
            XDG_RUNTIME_DIR=str(home),
            TMPDIR=str(root.parent),
        ),
    )
guest.close()
requests.close()
sink.close()


def words(*data):
    return struct.pack("<" + "I" * len(data), *data)


def msg(obj, op, *args):
    body = b"".join(a if isinstance(a, bytes) else words(a) for a in args)
    return words(obj, ((len(body) + 8) << 16) | op) + body


def string(s):
    b = s.encode() + b"\0"
    return words(len(b)) + b + b"\0" * (-len(b) % 4)


def events(*messages):
    host.sendall(b"".join(messages))


def key(code):
    events(msg(14, 3, 21, 101, code, 1), msg(14, 3, 22, 102, code, 0))


def get(s):
    b, files, _, _ = s.recvmsg(65536, 256)
    if not b:
        raise RuntimeError("early disconnect")
    fds = []
    for _, _, v in files:
        fds.extend(array.array("i", v))
    return b, fds


def cast(tag, arg=0, store=0):
    return b"CAST" + bytes([1, tag, 0, 0]) + struct.pack("<6Q", 1, 1, 17, 1, arg, store)


cancel = sys.argv[2] == "cancel"
stop_at = None


def stop(x, y):
    # Leave one image unacknowledged through revocation.
    if sys.argv[2] == "close":
        os.write(trigger, b"x")
        return
    if sys.argv[2] == "stale":
        control.send(cast(3, 1, 99))
        return
    events(
        msg(13, 0, 3, 9, x * 256, y * 256),
        msg(13, 2, 101, x * 256, y * 256),
        msg(13, 3, 4, 102, 272, 1),
        msg(13, 3, 5, 103, 272, 0),
        msg(13, 5),
    )


start = time.monotonic()
phase = "start"
incoming = b""
attached = None
pool = None
seen = []
draws = 0
red = (145, 34, 52)
blue = (25, 54, 83)
# Catppuccin Mocha: what fills Share, and the ink of Stop.
ACCENT = (245, 194, 231)
ALARM = (243, 139, 168)


def close(pic, color):
    """Black where a pixel is not `color`, give or take rounding."""
    parts = [
        band.point([255 if abs(v - want) < 4 else 0 for v in range(256)])
        for band, want in zip(pic.split(), color)
    ]
    return ImageChops.darker(ImageChops.darker(parts[0], parts[1]), parts[2])


def near(pic, box, color):
    return close(pic.crop(box), color).histogram()[255]


try:
    while phase != "done":
        remains = 18 - (time.monotonic() - start)
        if remains <= 0:
            raise RuntimeError(("timeout", phase, draws))
        available, _, _ = select.select([host, control, images], [], [], remains)
        if control in available:
            b, fds = get(control)
            assert not fds
            print("control", b[5], phase, flush=True)
            if b == cast(4, 1):
                assert phase in ("offered", "consented")
            elif b == cast(5):
                assert phase == "stopping"
                phase = "done"
                break
            else:
                raise RuntimeError("bad control")
        if images in available and phase != "done":
            assert not cancel and phase == ("resumed" if seen else "consented")
            header, fds = get(images)
            assert len(fds) == 1 and header[:56] == cast(6, 1, len(seen) + 1)
            w, h = struct.unpack("<II", header[56:])
            fd = fds[0]
            assert (
                os.fstat(fd).st_size == w * h * 4
                and fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15
            )
            data = os.pread(fd, w * h * 4, 0)
            os.close(fd)
            received = Image.frombytes("RGBA", (w, h), data, "raw", "BGRA").convert(
                "RGB"
            )
            colors = received.getcolors(1 << 24)
            print("image", w, h, "dominant", max(colors), flush=True)
            assert (w, h) == (576, 720 - 28) and colors == [
                (w * h, red if not seen else (193, 49, 66))
            ]
            seen.append((w, h))
            if len(seen) == 1:
                os.write(trigger, b"o")
            elif stop_at is not None:
                phase = "stopping"
                stop(*stop_at)
        if host not in available:
            continue
        b, fds = get(host)
        incoming += b
        for fd in fds:
            pool = fd
        while len(incoming) >= 8:
            obj, op, n = struct.unpack("<IHH", incoming[:8])
            if n > len(incoming):
                break
            body = incoming[8:n]
            incoming = incoming[n:]
            # The preview client assigns fixed object ids at startup.
            if obj == 1 and op == 0:
                events(
                    *(
                        msg(2, 0, i, string(name), ver)
                        for i, (name, ver) in enumerate(
                            [
                                ("wl_compositor", 4),
                                ("wl_shm", 1),
                                ("xdg_wm_base", 1),
                                ("wp_viewporter", 1),
                                ("wl_seat", 5),
                            ],
                            1,
                        )
                    ),
                    msg(3, 0, 1),
                )
            if obj == 9 and op == 1:
                attached = struct.unpack_from("<I", body)[0]
            if obj == 9 and op == 6:
                if phase == "start":
                    events(msg(8, 0, 3), msg(11, 0, 1152, 720, 0), msg(10, 0, 1))
                    phase = "apps"
                if attached is not None:
                    size = 1152 * 720 * 4
                    pixels = os.pread(pool, size, (attached - 16) * size)
                    pic = Image.frombytes("RGB", (1152, 720), pixels, "raw", "BGRX")
                    events(msg(attached, 0))
                    attached = None
                    draws += 1
                    if draws == 1:
                        events(msg(14, 1, 1, 9, 0))
                    colors = dict((rgb, num) for num, rgb in pic.getcolors(1 << 24))

                    if (
                        phase == "consented"
                        and len(seen) == 1
                        and colors.get((237, 187, 51), 0) > 10000
                    ):
                        # Prove the monitor actually contains the covering dialog.
                        assert pic.getpixel((620, 360)) == (237, 187, 51)
                        pic.save(base / "overlap-live.png")
                        os.write(trigger, b"r")
                        phase = "covered"
                    # Wait for the changed surface while the first slot is busy.
                    if (
                        phase == "covered"
                        and len(seen) == 1
                        and colors.get((193, 49, 66), 0) > 10000
                    ):
                        assert pic.getpixel((620, 360)) == (237, 187, 51)
                        assert not select.select([images], [], [], 0)[0]
                        control.send(cast(3, 1, 1))
                        phase = "resumed"
                    if (
                        phase == "apps"
                        and min(colors.get(red, 0), colors.get(blue, 0)) > 10000
                        and len(colors) > 12
                    ):
                        print("both clients", draws, flush=True)
                        control.send(cast(1, 2))
                        phase = "offered"
                    elif phase == "offered" and near(pic, (390, 220, 760, 500), ACCENT) > 1000:
                        pic.save(base / "picker-live.png")
                        if cancel:
                            key(28)
                            phase = "stopping"
                        else:
                            key(15)
                            key(28)
                            phase = "consented"
                    elif phase in ("consented", "resumed"):
                        # The Stop button is the only thing up there that is written in red.
                        box = close(pic.crop((396, 0, 756, 100)), ALARM).getbbox()
                        if box:
                            pic.save(base / "stop-live.png")
                            stop_at = (396 + (box[0] + box[2]) // 2, (box[1] + box[3]) // 2)
                            if len(seen) == 2:
                                phase = "stopping"
                                stop(*stop_at)
    assert len(seen) == (0 if cancel else 2)
    assert select.select([images], [], [], 2)[0] and not images.recv(64)
    assert cancel or stop_at is not None
    print("PASS", phase, draws)
finally:
    try:
        events(msg(11, 1))
    except OSError:
        pass
    try:
        os.killpg(child, signal.SIGTERM)
    except ProcessLookupError:
        pass
    os.waitpid(child, 0)
    os.close(trigger)
    private.cleanup()
