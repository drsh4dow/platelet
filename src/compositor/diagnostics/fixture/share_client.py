"""Two single-surface xdg clients for the private window sharing test."""

import array
import os
import pathlib
import select
import socket
import struct
import sys

if not __debug__:
    raise RuntimeError("assertions required")


path = os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"])
root = pathlib.Path(sys.argv[2]).resolve()
assert root.name.startswith("share-") and (root / "close").is_fifo()
assert pathlib.Path(path).resolve().is_relative_to(root.parent)
assert pathlib.Path(path).parent.name.startswith("platelet-headless-")
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(path)


def pack(v):
    return struct.pack("<I", v)


def string(v):
    b = v.encode() + b"\0"
    return pack(len(b)) + b + b"\0" * (-len(b) % 4)


def send(obj, op, *args, fd=None):
    body = b"".join(pack(v) if type(v) == int else v for v in args)
    data = pack(obj) + pack(((len(body) + 8) << 16) | op) + body
    if fd is None:
        s.sendall(data)
    else:
        assert s.sendmsg(
            [data], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", [fd]))]
        ) == len(data)


def read(n):
    b = b""
    while len(b) < n:
        chunk = s.recv(n - len(b))
        if not chunk:
            sys.exit()
        b += chunk
    return b


send(1, 1, 2)
send(1, 0, 3)
targets = {"wl_compositor": (4, 4), "wl_shm": (5, 1), "xdg_wm_base": (6, 1)}
w, h = 500, 400
name = sys.argv[1]
color = 0xFF193653 if name == "Blue" else 0xFF912234
obj = 10


def draw(obj, color, surface, w, h):
    assert 0 < w <= 1152 and 0 < h <= 720
    fd = os.memfd_create("isolated-window")
    pixels = pack(color) * (w * h)
    assert os.write(fd, pixels) == len(pixels)
    send(5, 0, obj, len(pixels), fd=fd)
    os.close(fd)
    send(obj, 0, obj + 1, 0, w, h, w * 4, 1)
    send(obj, 1)
    send(surface, 1, obj + 1, 0, 0)
    send(surface, 2, 0, 0, w, h)
    send(surface, 6)
    obj += 2
    return obj


cover = None
watch = [s]
if name == "Red":
    trigger = os.open(root / "close", os.O_RDONLY | os.O_NONBLOCK)
    watch.append(trigger)
while True:
    if s not in select.select(watch, [], [])[0]:
        command = os.read(trigger, 1)
        if command == b"o":
            # A distinct transient from the same client straddles the tiles.
            cover = obj
            obj += 3
            send(4, 0, cover)
            send(6, 2, cover + 1, cover)
            send(cover + 1, 1, cover + 2)
            send(cover + 2, 1, 9)
            send(cover + 2, 2, string("Private dialog"))
            send(cover, 6)
            continue
        if command == b"r":
            color = 0xFFC13142
            obj = draw(obj, color, 7, w, h)
            continue
        assert command == b"x"
        # Destroy the toplevel, keeping the process and its peer alive.
        send(9, 0)
        send(8, 0)
        send(7, 0)
        while s.recv(4096):
            pass
        sys.exit()
    id, op, size = struct.unpack("<IHH", read(8))
    b = read(size - 8)
    if id == 1 and op == 0:
        raise RuntimeError(b)
    if id == 2 and op == 0:
        n, length = struct.unpack_from("<II", b)
        iface = b[8 : 7 + length].decode()
        if iface in targets:
            dest, ver = targets.pop(iface)
            send(2, 0, n, string(iface), ver, dest)
    if id == 3:
        assert not targets
        send(4, 0, 7)
        send(6, 2, 8, 7)
        send(8, 1, 9)
        send(9, 2, string(name + " notes"))
        send(9, 3, string("org.example.Notes"))
        send(7, 6)
    if id == 6 and op == 0:
        send(6, 3, b)
    if id == 9 and op == 0:
        x, y = struct.unpack_from("<ii", b)
        w, h = x or w, y or h
    if id == 9 and op == 1:
        sys.exit()
    if id == 8 and op == 0:
        send(8, 4, b)
        obj = draw(obj, color, 7, w, h)
    if cover is not None and id == cover + 1 and op == 0:
        send(id, 4, b)
        obj = draw(obj, 0xFFEDBB33, cover, 480, 240)
