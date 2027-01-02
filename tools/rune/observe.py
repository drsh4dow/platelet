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


def composition(ti, trace, expected):
    """Check only completed text-input batches for a fresh field."""
    marked = seen = pending = preedit = False
    commits = []
    for event, args in re.findall(rf"{ti}\.(\w+)\((.*)\)", trace.replace("@", "#")):
        require(event not in ("leave", "disable", "delete_surrounding_text"),
                "focus lost or unexpected deletion during composition")
        if event == "preedit_string":
            preedit = args.split(",", 1)[0] not in ('""', "nil", "(null)", "null")
            pending = True
        if event == "commit_string":
            require(seen, "commit before first completed preedit")
            commits.append(args)
            pending = True
        if event == "done":
            # Every batch replaces the preedit. One without any clears it.
            marked, pending, preedit = preedit, False, False
            seen |= marked
    require(seen and not pending and not marked, "missing preedit, clear or done")
    require(commits == ([] if expected is None else [f'"{expected}"']),
            f"wrong composition result ({len(commits)} commits)")
