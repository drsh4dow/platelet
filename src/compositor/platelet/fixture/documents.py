#!/usr/bin/python3 -I
"""Recipients of documents on a private session bus: two apps, a portal, and a manager that starts real children.
They write down what arrived. After the test this compares it with literals of its own."""
import difflib
import json
import os
import re
import resource
import signal
import subprocess
import sys
import threading
from urllib.parse import unquote_to_bytes

DIR = b"/tmp/run/set #?%/"
URL = "file:///tmp/run/set%20%23%3F%25/"
BODIES = {b"sheet-\xff": b"raw\0\xff", b"sheet-%FF": b"percent\0", b"sheet-\xef\xbf\xbd": b"replacement\0"}
RAW, LITERAL, REPLACED = (URL + "sheet-" + end for end in ("%FF", "%25FF", "%EF%BF%BD"))
RAW_BODY, LITERAL_BODY, REPLACED_BODY = (body.hex() for body in BODIES.values())
P_RAW = "/tmp/run/set #?%/sheet-\udcff"
P_LITERAL, P_REPLACED = "/tmp/run/set #?%/sheet-%FF", "/tmp/run/set #?%/sheet-\ufffd"
WORK = "/tmp/run/work α"
ME = "/tmp/run/reader"
STARTER = "/tmp/run/platelet"
compared = []

# What each step of document_client_tests.blood must cause, and nothing else.
EXPECTED = [
    ("child", WORK, [ME, "", "$();*", P_RAW, P_LITERAL, P_REPLACED, "--end"], [RAW_BODY, LITERAL_BODY, REPLACED_BODY]),
    ("child", WORK, [ME, P_RAW], [RAW_BODY]),
    ("child", WORK, [ME, "--in-terminal", P_RAW], [RAW_BODY]),
    ("failed", 127),
    ("failed", 126),
    ("failed", 126),
    ("failed", 126),
    ("child", WORK, [ME, "", "$();*", P_LITERAL, P_REPLACED, "--end"], [LITERAL_BODY, REPLACED_BODY]),
    ("child", WORK, [ME, "", "$();*", RAW, "--end"], [RAW_BODY]),
    ("child", WORK, [ME, "", "$();*", LITERAL, "--end"], [LITERAL_BODY]),
    ("child", WORK, [ME, "", "$();*", REPLACED, "--end"], [REPLACED_BODY]),
    ("child", WORK, [ME, "--in-terminal", P_LITERAL], [LITERAL_BODY]),
    ("org.example.Sheet", "Open", [RAW, LITERAL, REPLACED], [RAW_BODY, LITERAL_BODY, REPLACED_BODY]),
    ("org.example.Sheet", "Activate", [], []),
    ("org.example.Sheet", "Open", [LITERAL, URL + "denied"], [LITERAL_BODY, "EACCES"]),
    ("org.example.Quits", "Open", [LITERAL], [LITERAL_BODY]),
    ("portal", "OpenFile", [], [RAW_BODY]),
    ("portal", "OpenFile", [], [LITERAL_BODY]),
    ("portal", "OpenFile", [], [REPLACED_BODY]),
]


def contents(path):
    try:
        with open(path, "rb") as f:
            return f.read(128).hex()
    except PermissionError:
        return "EACCES"


def child():
    with open("/proc/self/cmdline", "rb") as f:
        words = f.read().split(b"\0")[:-1]
    words = words[words.index(os.fsencode(sys.argv[0])):]
    paths = [unquote_to_bytes(w[7:]) if w.startswith(b"file:///") else w for w in words[1:]]
    seen = [contents(p) for p in paths if p.startswith(DIR)]
    print(json.dumps([os.getcwd(), [os.fsdecode(w) for w in words], seen]))


def service(words, folder, sigpipe=signal.SIG_IGN, extra=True):
    """Starts a program as a service manager does, with things that a careless step in between would lose."""
    def prepare():
        signal.signal(signal.SIGPIPE, sigpipe)
        signal.signal(signal.SIGUSR2, signal.SIG_IGN)
        signal.pthread_sigmask(signal.SIG_BLOCK, [signal.SIGWINCH])
        resource.setrlimit(resource.RLIMIT_NOFILE, (512, 2048))
        os.umask(0o027)
        os.nice(1)
        if extra:
            os.dup2(1, 7)
    env = {b"LANG": b"C.UTF-8", b"PATH": b"/tmp/run/none:/tmp/run:/usr/bin", b"EMPTY": b"", b"RAW": b"\xff=%41\n", b"DISPLAY": b":7", b"0": b"odd"}
    return subprocess.run(words, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=sys.stderr, preexec_fn=prepare,
                          restore_signals=False, close_fds=False, start_new_session=True, timeout=8)


def compare(words, folder, troubles):
    """The same start with a probe in the app's place must give it what a plain start does."""
    at = words.index(STARTER) + 2
    raw = [b"/tmp/run/probe", DIR + b"sheet-\xff", b"%41"]
    plain = [w.encode() for w in words[:at - 2]] + raw
    through = words[:at] + ["/tmp/run/probe", "/tmp/run/set #?%25/sheet-%FF", "%2541"]
    steady = lambda ran: re.sub(rb"pipe:\[\d+\]", b"pipe", ran.stdout)
    wanted, got = steady(service(plain, folder)), steady(service(through, folder))
    if got != wanted or b"377" not in got:
        troubles.append("another start than a plain one:\n" + "\n".join(difflib.unified_diff(wanted.decode().split("\n"), got.decode().split("\n"), lineterm="")))
    for fault in ({"sigpipe": signal.SIG_DFL}, {"extra": False}):
        assert steady(service(through, folder, **fault)) != wanted, "a planted difference went unnoticed"
    compared.append(len(got))


def differences(events):
    """Says where the recipients saw something else than one ordered delivery each."""
    return [(i, a, b) for i, (a, b) in enumerate(zip(events + [None] * 99, EXPECTED + [None] * 99)) if a != b]


def controls():
    swapped = [EXPECTED[1], EXPECTED[0], *EXPECTED[2:]]
    near = [("child", WORK, [ME, P_REPLACED], [REPLACED_BODY]) if i == 1 else e for i, e in enumerate(EXPECTED)]
    joined = [("child", WORK, [ME, "", "$();*", f"{P_LITERAL} {P_REPLACED}", "--end"], []), *EXPECTED[1:]]
    other = [("org.example.Quits", *e[1:]) if e[0] == "org.example.Sheet" else e for e in EXPECTED]
    label = [*EXPECTED[:16], EXPECTED[18], *EXPECTED[17:]]
    replay = [*EXPECTED[:16], EXPECTED[15], *EXPECTED[16:]]
    for fault in (swapped, near, joined, other, label, replay, EXPECTED[:-1], []):
        assert differences(fault), "a planted fault went unnoticed"
    assert not differences(list(EXPECTED))


def main(command):
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib

    controls()
    os.mkdir(DIR)
    os.mkdir(WORK)
    for i, (name, body) in enumerate(BODIES.items()):
        with open(DIR + name, "xb") as f:
            f.write(body)
        # The portal gets a descriptor, so the test needs no name of its own for these bytes.
        os.link(DIR + name, f"/tmp/run/open-{i}")
    os.close(os.open(DIR + b"denied", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0))
    address = "unix:path=/tmp/run/bus"
    daemon = subprocess.Popen(["/usr/bin/dbus-daemon", "--session", "--nofork", "--nopidfile", "--print-address=1", "--address=" + address],
                              stdout=subprocess.PIPE)
    daemon.stdout.readline()
    events, troubles = [], []
    xml = Gio.DBusNodeInfo.new_for_xml("""<node>
      <interface name="org.freedesktop.Application">
        <method name="Activate"><arg type="a{sv}" direction="in"/></method>
        <method name="Open"><arg type="as" direction="in"/><arg type="a{sv}" direction="in"/></method>
      </interface>
      <interface name="org.freedesktop.portal.OpenURI">
        <method name="OpenFile"><arg type="s" direction="in"/><arg type="h" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method>
      </interface>
      <interface name="org.freedesktop.systemd1.Manager">
        <method name="Subscribe"/>
        <method name="StartTransientUnit"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a(sv)" direction="in"/>
          <arg type="a(sa(sv))" direction="in"/><arg type="o" direction="out"/></method>
      </interface>
    </node>""")

    def opened(name, conn, method, args, call):
        uris = args[0] if method == "Open" else []
        seen = [contents(unquote_to_bytes(uri[7:])) for uri in uris]
        events.append((name, method, uris, seen))
        assert args[-1] == {}
        if name == "org.example.Quits":
            # Gone after it took the documents, so that nobody ever answers.
            conn.close_sync(None)
        elif "EACCES" in seen:
            call.return_dbus_error("org.example.ReadError", "one of the files can't be read")
        else:
            call.return_value(None)

    def portal(conn, sender, args, call):
        fds = call.get_message().get_unix_fd_list()
        assert args == ("", 0, {}) and fds.get_length() == 1
        with os.fdopen(fds.get(0), "rb") as f:
            events.append(("portal", "OpenFile", [], [f.read(128).hex()]))
        request = f"/org/freedesktop/portal/desktop/request/r{len(events)}"
        call.return_value(GLib.Variant("(o)", (request,)))
        code = {RAW_BODY: 0, LITERAL_BODY: 1, REPLACED_BODY: 2}[events[-1][3][0]]
        # Somebody else's answer comes first.
        for path, answer in ((request + "0", 0), (request, code)):
            conn.emit_signal(sender, path, "org.freedesktop.portal.Request", "Response", GLib.Variant("(ua{sv})", (answer, {})))

    def manager(conn, sender, method, args, call):
        if method == "Subscribe":
            call.return_value(None)
            return
        unit, _, properties, _ = args
        properties = dict(properties)
        [(program, words, flags)] = properties["ExecStartEx"]
        assert program == words[0] and flags == ["no-env-expand"]
        # As systemd: a check that fails ends the job, and so does a program that can't be run.
        status = 0
        for checker, check, how in properties.get("ExecStartPreEx", []):
            assert checker == check[0] and how == ["no-env-expand"]
            # Env stands in for Foot, and only that can check its own options.
            if check == ["/usr/bin/env", "--config=/dev/null", "--check-config", "--", "true"]:
                continue
            status = status or service(check, properties["WorkingDirectory"]).returncode
        if status:
            events.append(("failed", status))
        else:
            ran = service(words, properties["WorkingDirectory"])
            events.append(("child", *json.loads(ran.stdout)))
            if STARTER in words:
                compare(words, properties["WorkingDirectory"], troubles)
        call.return_value(GLib.Variant("(o)", ("/job/1",)))
        conn.emit_signal(sender, "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager", "JobRemoved",
                         GLib.Variant("(uoss)", (1, "/job/1", unit, "failed" if status else "done")))

    def receives(name):
        def receive(conn, sender, path, interface, method, params, call):
            try:
                args = params.unpack()
                if name == "portal":
                    portal(conn, sender, args, call)
                elif name == "manager":
                    manager(conn, sender, method, args, call)
                else:
                    opened(name, conn, method, args, call)
            except Exception as error:
                troubles.append(repr(error))
                call.return_dbus_error("org.example.Broken", repr(error))
        return receive

    connections = []
    flags = Gio.DBusConnectionFlags
    for name, bus_name, path, interface in (
        ("org.example.Sheet", "org.example.Sheet", "/org/example/Sheet", "org.freedesktop.Application"),
        ("org.example.Quits", "org.example.Quits", "/org/example/Quits", "org.freedesktop.Application"),
        ("portal", "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop", "org.freedesktop.portal.OpenURI"),
        ("manager", "org.freedesktop.systemd1", "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager"),
    ):
        conn = Gio.DBusConnection.new_for_address_sync(address, flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION, None, None)
        conn.set_exit_on_close(False)
        conn.register_object(path, xml.lookup_interface(interface), receives(name), None, None)
        owned = conn.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "RequestName",
                               GLib.Variant("(su)", (bus_name, 4)), None, Gio.DBusCallFlags.NONE, 2000, None)
        assert owned.unpack() == (1,)
        connections.append(conn)
    loop = GLib.MainLoop()
    worker = threading.Thread(target=loop.run, daemon=True)
    worker.start()
    status = subprocess.run(command).returncode
    loop.quit()
    worker.join(2)
    daemon.send_signal(signal.SIGTERM)
    daemon.wait(5)
    wrong = differences(events)
    for i, got, wanted in wrong:
        print(f"delivery {i}: got {got}\n  wanted {wanted}", file=sys.stderr)
    for trouble in troubles:
        print("recipient:", trouble, file=sys.stderr)
    print(f"recipients saw {len(events)} deliveries, {len(wrong)} wrong; 8 planted faults were noticed")
    print(f"{len(compared)} starts were compared with a plain one: {compared}")
    return 1 if status or wrong or troubles or len(compared) != 3 else 0


if __name__ == "__main__":
    if os.path.basename(sys.argv[0]) == "reader":
        child()
    else:
        sys.exit(main(sys.argv[1:]))
