"""Corrupt a copy of an actual trial trace. A missing fault must fail the run."""
from observe import Settings, composition, find, require


def refused(check, message):
    try:
        check()
    except AssertionError as error:
        require(message in str(error), f"wrong rejection: {error}")
        return
    raise AssertionError(f"accepted planted fault: {message}")


def window_controls(client):
    trace = client.trace
    resize = find(trace, rf"{client.top}\.resize\(wl_seat#\d+, (\d+), 10\)")
    require(resize[1] != "0", "invalid live press serial")
    stale = trace[:resize.start(1)] + "0" + trace[resize.end(1):]
    refused(lambda: Settings(stale).resize(), "wrong seat or press serial")
    foreign = trace.replace(f"{client.keyboard}.key(", "wl_keyboard#0.key(")
    refused(lambda: Settings(foreign).interactions(), "did not receive")
    missing = trace.replace(f"{client.surface}.enter(", "wl_surface#0.enter(")
    refused(lambda: Settings(missing).scales(), "unexpected Settings output sequence")
    # The same pixels with the final press delivered above the field must fail.
    end = client.gestures()[-1][1]
    click = find(trace[end:], r"wl_pointer#\d+\.button\(\d+, \d+, 272, 1\)")
    at = end + click.start()
    shift = f"{client.pointer}.motion(0, 100.00000000, 20.00000000)\n"
    refused(lambda: Settings(trace[:at] + shift + trace[at:]).interactions(), "field click missed")


def ime_control(ti, segment, expected):
    if expected:
        commit = find(segment, rf'{ti}\.commit_string\("{expected}"\)')
        fault = segment[:commit.start()] + commit[0] + "\n" + segment[commit.start():]
    else:
        fault = segment + f'\n{ti}.commit_string("x")\n{ti}.done(1)\n'
    refused(lambda: composition(ti, fault, expected), "wrong composition result")
