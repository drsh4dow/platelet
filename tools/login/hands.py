"""A keyboard and a mouse as the kernel shows them. Lines on standard input: `keys PAUSE_MS a b ctrl+c`, `move RIGHT DOWN`, `click`."""
import fcntl, os, struct, sys, time

KEYS = {"esc": 1, "enter": 28, "ctrl": 29, "alt": 56, "space": 57, "up": 103, "left": 105, "right": 106, "down": 108, "super": 125}
for first, letters in ((16, "qwertyuiop"), (30, "asdfghjkl"), (44, "zxcvbnm")):
    KEYS.update({letter: first + i for i, letter in enumerate(letters)})
EVENTS, KEY_BIT, AXIS_BIT, SETUP, CREATE = 0x40045564, 0x40045565, 0x40045566, 0x405C5503, 0x5501


def device(name, kinds, keys, axes=()):
    f = os.open("/dev/uinput", os.O_WRONLY)
    for request, values in ((EVENTS, kinds), (KEY_BIT, keys), (AXIS_BIT, axes)):
        for value in values:
            fcntl.ioctl(f, request, value)
    fcntl.ioctl(f, SETUP, struct.pack("HHHH80sI", 3, 1, len(name), 1, name.encode(), 0))
    fcntl.ioctl(f, CREATE)
    return f


def say(f, *events):
    for event in (*events, (0, 0, 0)):
        os.write(f, struct.pack("llHHi", 0, 0, *event))
    time.sleep(0.01)


keyboard, mouse = device("Trial keyboard", (1,), range(1, 240)), device("Trial mouse", (1, 2), (0x110, 0x111), (0, 1))
print("ready", flush=True)
for line in sys.stdin:
    what, *rest = line.split()
    if what == "keys":
        for chord in rest[1:]:
            codes = [KEYS[key] for key in chord.split("+")]
            for code in codes:
                say(keyboard, (1, code, 1))
            for code in reversed(codes):
                say(keyboard, (1, code, 0))
            time.sleep(int(rest[0]) / 1000)
    elif what == "move":
        for _ in range(20):
            say(mouse, (2, 0, int(rest[0]) // 20), (2, 1, int(rest[1]) // 20))
    elif what == "click":
        say(mouse, (1, 0x110, 1))
        say(mouse, (1, 0x110, 0))
