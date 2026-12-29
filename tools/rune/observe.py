"""Read only the disposable Settings client's WAYLAND_DEBUG=client stream."""
import re


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def find(trace, pattern):
    hit = re.search(pattern, trace)
    require(hit, f"missing client event: {pattern}")
    return hit


def advertised(trace):
    advertised = set(re.findall(r'wl_registry[@#]\d+\.global\(\d+, "(\w+)", \d+\)', trace))
    require("xdg_wm_base" in advertised, "no registry enumeration")
    return advertised


class Settings:
    def __init__(self, trace):
        self.trace = t = trace.replace("@", "#")
        self.top = find(t, r'(xdg_toplevel#\d+)\.set_title\("Settings"\)').group(1)
        self.shell = find(t, rf"(xdg_surface#\d+)\.get_toplevel\(new id {self.top}\)").group(1)
        self.surface = find(t, rf"\.get_xdg_surface\(new id {self.shell}, (wl_surface#\d+)\)").group(1)
        self.keyboard = find(t, rf"(wl_keyboard#\d+)\.enter\(\d+, {self.surface},").group(1)
        self.redraw(t)

    def redraw(self, tail):
        attached = find(tail, rf"{self.surface}\.attach\(wl_buffer#\d+,")
        find(tail[attached.end():], rf"{self.surface}\.commit\(\)")

    def gestures(self):
        # Platelet releases and leaves the client when taking over the drag.
        seat, pointer = find(self.trace, r"(wl_seat#\d+)\.get_pointer\(new id (wl_pointer#\d+)\)").groups()
        self.pointer = pointer
        on_window = False
        pressed = None
        actions = []
        for event in re.finditer(rf"({pointer}|{self.top})\.(\w+)\((.*)\)", self.trace):
            obj, name, args = event.groups()
            fields = args.split(", ")
            if obj == pointer:
                if name == "enter":
                    on_window = fields[1] == self.surface
                if name == "leave":
                    on_window = False
                    pressed = None
                if name == "button" and fields[2] == "272":
                    require(on_window, "button outside Settings")
                    pressed = fields[0] if fields[3] == "1" else None
            elif name in ("resize", "move"):
                require(pressed and fields[:2] == [seat, pressed], "wrong seat or press serial")
                require(fields[2:] == (["10"] if name == "resize" else []), "wrong drag edge")
                actions.append((name, event.end()))
                pressed = None
        return actions

    def resize(self):
        actions = self.gestures()
        require(actions and actions[0][0] == "resize", "no corner resize")
        tail = self.trace[actions[0][1]:actions[1][1] if len(actions) > 1 else None]
        size = find(tail, rf"{self.top}\.configure\(420, 320,")
        tail = tail[size.end():]
        serial = find(tail, rf"{self.shell}\.configure\((\d+)\)").group(1)
        ack = find(tail, rf"{self.shell}\.ack_configure\({serial}\)")
        self.redraw(tail[ack.end():])

    def scales(self):
        # Rune binds wl_output v3 (no name); identify each by its unique mode.
        modes = {obj: (int(w), int(h)) for obj, w, h in re.findall(
            r"(wl_output#\d+)\.mode\(\d+, (\d+), (\d+),", self.trace)}
        enters = list(re.finditer(rf"{self.surface}\.enter\((wl_output#\d+)\)", self.trace))
        actual = [modes.get(entry.group(1)) for entry in enters]
        require(actual == [(600, 480), (900, 720), (1200, 960), (600, 480)],
                f"unexpected Settings output sequence: {actual}")
        for i, expected in enumerate(["1", "2", "2", "1"]):
            end = enters[i + 1].start() if i + 1 < len(enters) else len(self.trace)
            scales = re.findall(rf"{self.surface}\.set_buffer_scale\((\d+)\)", self.trace[:end])
            require(scales and scales[-1] == expected, f"wrong buffer scale at {actual[i]}")

    def keys(self, expected):
        received = []
        focused = False
        for event, args in re.findall(rf"{self.keyboard}\.(\w+)\((.*)\)", self.trace):
            fields = args.split(", ")
            if event == "enter":
                focused = fields[1] == self.surface
            elif event == "leave":
                focused = False
            elif event == "key" and fields[3] == "1" and int(fields[2]) in expected:
                require(focused, "key delivered outside Settings")
                received.append(int(fields[2]))
        require(received == expected, "Settings did not receive Tab, K, E, Y, X, BackSpace once in order")

    def interactions(self):
        self.resize()
        actions = self.gestures()
        require([name for name, _ in actions] == ["resize", "move", "move", "move"],
                "expected a resize, three title drags and no drag on field click")
        self.scales()
        self.keys([15, 37, 18, 21, 45, 14])
        after = self.trace[actions[-1][1]:]
        click = find(after, rf"{self.pointer}\.button\(\d+, \d+, 272, 1\)")
        positions = re.findall(rf"{self.pointer}\.(?:enter|motion)\([^)]*, ([\d.]+), ([\d.]+)\)",
                               after[:click.start()])
        require(positions and tuple(map(float, positions[-1])) == (100, 50), "field click missed")
        key = find(after[click.end():], rf"{self.keyboard}\.key\(\d+, \d+, 21, 1\)")
        self.redraw(after[click.end() + key.end():])


def composition(ti, trace, expected):
    """Check only completed text-input batches for a fresh field."""
    marked = seen = pending = False
    commits = []
    for event, args in re.findall(rf"{ti}\.(\w+)\((.*)\)", trace.replace("@", "#")):
        require(event not in ("leave", "disable", "delete_surrounding_text"),
                "focus lost or unexpected deletion during composition")
        if event == "preedit_string":
            marked = args.split(",", 1)[0] not in ('""', "nil", "(null)", "null")
            pending = True
        if event == "commit_string":
            require(seen, "commit before first completed preedit")
            commits.append(args)
            # done applies the new preedit after the commit, regardless of
            # delivery order. A commit alone replaces the previous preedit.
            if not pending:
                marked = False
            pending = True
        if event == "done":
            seen |= marked
            pending = False
    require(seen and not pending and not marked, "missing preedit, clear or done")
    require(commits == ([] if expected is None else [f'"{expected}"']),
            f"wrong composition result ({len(commits)} commits)")
