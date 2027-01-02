"""Corrupt a copy of an actual trial trace. A missing fault must fail the run."""
from observe import composition, find, require


def refused(check, message):
    try:
        check()
    except AssertionError as error:
        require(message in str(error), f"wrong rejection: {error}")
        return
    raise AssertionError(f"accepted planted fault: {message}")


def ime_control(ti, segment, expected):
    if expected:
        commit = find(segment, rf'{ti}\.commit_string\("{expected}"\)')
        fault = segment[:commit.start()] + commit[0] + "\n" + segment[commit.start():]
    else:
        fault = segment + f'\n{ti}.commit_string("x")\n{ti}.done(1)\n'
    refused(lambda: composition(ti, fault, expected), "wrong composition result")
