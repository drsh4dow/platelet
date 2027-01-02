"""What a person sees of the battery on a display of 1024 by 768: `eye.py CARD [PICTURE.png]` reads what the kernel shows there.

Prints `sign`, one of none, battery, charging, alarm and plug, whether there is a warning `card`, and how many `columns` the
chart in the battery's menu has."""
import ctypes, fcntl, mmap, os, struct, sys, zlib

card = os.open(sys.argv[1], os.O_RDWR | os.O_CLOEXEC)


def ask(number, form, *values, way=3):
    data = bytearray(struct.pack(form, *values))
    fcntl.ioctl(card, way << 30 | len(data) << 16 | 0x64 << 8 | number, data)
    return struct.unpack(form, data)


ask(0x0D, "QQ", 2, 1, way=1)  # all planes
planes = (ctypes.c_uint32 * 64)()
count = ask(0xB5, "QII", ctypes.addressof(planes), 64, 0)[1]
buffers = [ask(0xB6, "IIIIIIQ", plane, 0, 0, 0, 0, 0, 0)[2] for plane in planes[:count]]
buffer = next((b for b in buffers if b), 0)
if not buffer:
    sys.exit("dark")
shown = ask(0xCE, "IIIII4I4I4I4x4Q", buffer, *[0] * 20)
width, height, handle, pitch, offset = shown[1], shown[2], shown[5], shown[9], shown[13]
file = ask(0x2D, "IIi", handle, os.O_RDWR | os.O_CLOEXEC, -1)[2]
memory = mmap.mmap(file, pitch * height + offset, mmap.MAP_SHARED, mmap.PROT_READ)


def at(x, y):
    place = offset + y * pitch + x * 4
    blue, green, red = memory[place : place + 3]
    return red, green, blue


def count_in(xs, ys, test):
    return sum(test(*at(x, y)) for y in ys for x in xs)


bright = lambda r, g, b: min(r, g, b) > 130
alarm = lambda r, g, b: r > 220 and 120 < g < 160 and 140 < b < 190
good = lambda r, g, b: g > 120 and g - r > 25 and g - b > 25
# Signs are 36 apart, and the power sign is the last one before the clock. Without a battery another one takes its place.
places = [range(x - 15, x + 15) for x in (876, 911, 947)]
there = [count_in(p, range(4, 25), lambda *c: bright(*c) or good(*c) or alarm(*c)) > 8 for p in places]
here = places[1]
if not all(there):
    sign = "none"
elif count_in(here, range(4, 25), alarm) > 100:
    sign = "alarm"
elif count_in(here, range(4, 25), good) > 3:
    sign = "charging"
else:
    used = [x for x in here if count_in([x], range(6, 23), bright)]
    sign = "battery" if used[-1] - used[0] > 12 else "plug"
# The sign on the card has the color of an alarm, and nothing in the menu has it there.
warning = count_in(range(664, 712), range(40, 104), alarm) > 30
line = [sum(at(x, 170)) > 300 for x in range(708, 1012)]
columns = sum(a and not b for a, b in zip(line, line[1:]))
print(f"sign {sign}, card {'yes' if warning else 'no'}, columns {columns}")

if len(sys.argv) > 2:
    rows = b"".join(b"\0" + bytes(v for x in range(width) for v in at(x, y)) for y in range(height))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(sys.argv[2], "wb") as out:
        out.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
