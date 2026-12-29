"""One restricted consumer of the portal's synthetic publisher, on a private PipeWire daemon.

The manager stands in for the portal frontend: it alone grants a client the one node that was shared.
"""

import json
import os
import re
import select
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if not __debug__:
    raise RuntimeError("assertions required")

CONFIG = """
context.properties = { core.daemon = true core.name = share-test support.dbus = false }
context.spa-libs = { support.* = support/libspa-support }
context.modules = [
    { name = libpipewire-module-protocol-native
      args = { sockets = [ { name = "share-app" } { name = "share-manager" } ] } }
    { name = libpipewire-module-client-node }
    { name = libpipewire-module-spa-node-factory }
    { name = libpipewire-module-link-factory }
    { name = libpipewire-module-access
      args = { access.socket = { share-app = "restricted" share-manager = "unrestricted" } } }
]
context.objects = [
    { factory = spa-node-factory args = {
        factory.name = support.node.driver node.name = Dummy-Driver
        node.group = pipewire.dummy priority.driver = 20000 } }
]
"""
W, H = 64, 32
READ, USE = 0o400, 0o700  # pw-cli takes the permission bits as a number.
GRAB = r"""
import os, sys, threading, time
import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst
Gst.init(None)
line = Gst.parse_launch(
    f"pipewiresrc fd={sys.argv[1]} target-object={sys.argv[2]} always-copy=true resend-last=false "
    "keepalive-time=0 do-timestamp=false ! video/x-raw,format=BGRA ! "
    "appsink name=out sync=false max-buffers=8 drop=false")
out = line.get_by_name("out")
def leave():
    print("end", flush=True)
    os._exit(0)  # The element waits without limit for a stream that never starts.
threading.Timer(float(sys.argv[3]), leave).start()
print("ready", flush=True)
line.set_state(Gst.State.PLAYING)  # Waits for the manager's grant.
while True:
    sample = out.emit("try-pull-sample", 200 * Gst.MSECOND)
    message = line.get_bus().pop_filtered(Gst.MessageType.ERROR)
    if message:
        print("error", message.parse_error()[0].message.replace("\n", " "), flush=True)
        leave()
    if sample:
        buffer = sample.get_buffer()
        print("frame", buffer.extract_dup(0, buffer.get_size()).hex(), flush=True)
"""


def expected(red):
    return b"".join(struct.pack("4B", x, y, red, 255) for y in range(H) for x in range(W))


class Rig:
    def __init__(self, root, portal):
        self.root, self.portal = root, portal
        self.env = dict(
            PATH="/usr/bin", LANG="C.UTF-8", HOME=str(root), TMPDIR=str(root),
            XDG_RUNTIME_DIR=str(root), XDG_CONFIG_HOME=str(root), XDG_DATA_HOME=str(root), XDG_CACHE_HOME=str(root),
            PIPEWIRE_RUNTIME_DIR=str(root),
            DBUS_SESSION_BUS_ADDRESS=f"unix:path={root}/none", DBUS_SYSTEM_BUS_ADDRESS=f"unix:path={root}/none",
        )
        (root / "daemon.conf").write_text(CONFIG)
        self.daemon = subprocess.Popen(
            ["/usr/bin/pipewire", "-c", str(root / "daemon.conf")], env=self.env, cwd=root, stdin=subprocess.DEVNULL)
        self.connect("share-app").close()
        self.manager = subprocess.Popen(
            ["/usr/bin/pw-cli", "-r", "share-manager"], env=self.env, stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL, text=True)

    def connect(self, name):
        until = time.monotonic() + 5
        while time.monotonic() < until:
            peer = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                peer.connect(str(self.root / name))
                return peer
            except (FileNotFoundError, ConnectionRefusedError):
                peer.close()
                time.sleep(0.02)
        raise RuntimeError("the private daemon does not listen")

    def dump(self):
        run = subprocess.run(["/usr/bin/pw-dump", "-r", "share-manager"], env=self.env, capture_output=True, timeout=5, check=True)
        return {item["id"]: item for item in json.loads(run.stdout)}

    def command(self, line):
        self.manager.stdin.write(line + "\n")
        self.manager.stdin.flush()

    def apps(self, all):
        return [i for i, item in all.items() if item["type"].endswith(":Client")
                and item["info"]["props"].get("pipewire.access") == "restricted"]

    def client(self):
        """The daemon's id for the only app that is connected."""
        def only(all):
            apps = self.apps(all)
            assert len(apps) < 2, apps
            return apps[0] if apps else None
        return self.wait(only, "client")

    def alone(self):
        self.wait(lambda all: None if self.apps(all) else True, "end of the last app")

    def wait(self, look, what, seconds=5):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            found = look(self.dump())
            if found is not None:
                return found
            time.sleep(0.05)
        raise RuntimeError(f"no {what}")

    def grant(self, client, node=None):
        """What the portal frontend grants: itself, the factory for a stream's own node, and the shared one."""
        factory = next(i for i, item in self.dump().items() if item["type"].endswith(":Factory")
                       and item["info"]["props"]["factory.name"] == "client-node")
        rows = [f"{factory} {READ}"] + ([f"{node} {USE}"] if node is not None else [])
        for row in ["-1 0", *rows, f"0 {USE}"]:
            self.command(f"permissions {client} {row}")

    def publish(self):
        stop, control = socket.socketpair()
        peer = self.connect("share-manager")
        launch = ("import fcntl,os,sys\n"
                  "fds=[fcntl.fcntl(int(x),fcntl.F_DUPFD_CLOEXEC,5) for x in sys.argv[2:]]\n"
                  "for to,fd in enumerate(fds,3): os.dup2(fd,to,inheritable=True)\n"
                  "os.closerange(5,1024)\nos.execv(sys.argv[1],[sys.argv[1],'--pipewire-fixture'])\n")
        helper = subprocess.Popen(
            [sys.executable, "-c", launch, self.portal, str(peer.fileno()), str(control.fileno())], env=self.env,
            pass_fds=(peer.fileno(), control.fileno()), stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        peer.close()
        control.close()
        line = read(helper, 5)
        assert line.startswith("synthetic node "), line
        node = int(line.split()[-1])
        return helper, stop, node, self.dump()[node]["info"]["props"]["object.serial"]

    def consume(self, serial, seconds):
        self.alone()
        peer = self.connect("share-app")
        reader = subprocess.Popen(
            [sys.executable, "-c", GRAB, str(peer.fileno()), str(serial), str(seconds)], env=self.env,
            pass_fds=(peer.fileno(),), stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        peer.close()
        return reader

    def stream(self, client):
        return self.wait(lambda all: next((
            i for i, item in all.items() if item["type"].endswith(":Node")
            and item["info"]["props"].get("client.id") == client), None), "stream node")

    def link(self, node, reader):
        """What the session manager does for a client that it granted the node."""
        def ports(all):
            of = {d: [i for i, item in all.items() if item["type"].endswith(":Port") and item["info"]["direction"] == d
                      and item["info"]["props"]["node.id"] == n] for d, n in (("output", node), ("input", reader))}
            return (of["output"][0], of["input"][0]) if of["output"] and of["input"] else None
        out, into = self.wait(ports, "ports")
        self.command(f"create-link {node} {out} {reader} {into}")

    def close(self):
        for process in (self.manager, self.daemon):
            process.terminate()
            process.wait(timeout=5)


def read(process, seconds):
    if not select.select([process.stdout], [], [], seconds)[0]:
        return ""
    return process.stdout.readline().decode().strip()


def seen(rig, node):
    """The nodes that a fresh client can enumerate, after the manager granted it `node` or nothing."""
    rig.alone()
    peek = subprocess.Popen(["/usr/bin/pw-dump", "-r", "share-app"], env=rig.env, stdout=subprocess.PIPE)
    rig.grant(rig.client(), node)
    out, _ = peek.communicate(timeout=5)
    return {item["id"] for item in json.loads(out) if item["type"].endswith(":Node")}


def finish(reader):
    rest, _ = reader.communicate(timeout=8)
    return rest.decode().split("\n")


def exercise(rig):
    helper, stop, node, serial = rig.publish()
    print("shared node", node, "serial", serial, flush=True)
    # The same listing, with the grant and without it.
    assert seen(rig, node) == {node}, "the granted client must see the shared node and no other"
    assert seen(rig, None) == set(), "a client without a grant sees a node"
    print("only a granted client can list the node", flush=True)

    # An app that was not chosen names the right node, and even the manager's link can't hand it frames.
    stranger = rig.consume(serial, 2)
    assert read(stranger, 5) == "ready"
    client = rig.client()
    rig.grant(client, None)
    rig.link(node, rig.stream(client))
    lines = finish(stranger)
    assert not any(line.startswith("frame") for line in lines), "a stranger received a frame"
    print("a stranger with the serial got no frame:", [l[:60] for l in lines if l], flush=True)

    reader = rig.consume(serial, 6)
    assert read(reader, 5) == "ready"
    client = rig.client()
    rig.grant(client, node)
    rig.link(node, rig.stream(client))
    frames = []
    while len(frames) < 2:
        line = read(reader, 6)
        assert line.startswith("frame"), (line[:80], len(frames))
        frames.append(bytes.fromhex(line.split()[1]))
    assert frames == [expected(37), expected(193)], "the pixels differ"
    print("both frames match in all", W * H, "pixels", flush=True)

    # Stop while the consumer is still connected and linked.
    stop.sendall(b"x")
    assert helper.wait(timeout=4) == 0
    assert node not in rig.dump(), "the node outlived Stop"
    assert not any(line.startswith("frame") for line in finish(reader)), "a frame came after Stop"
    print("Stop removed the node, and no frame came after it", flush=True)
    stop.close()
    return node, serial


def listed(app):
    """The serials of the nodes that the connected `pw-cli` shows now."""
    app.stdin.write(b"list-objects Node\n")
    app.stdin.flush()
    text = b""
    while select.select([app.stdout], [], [], 0.4)[0]:
        more = os.read(app.stdout.fileno(), 65536)
        assert more, "the app lost its connection"
        text += more
    text = text.partition(b"list-objects Node")[2]  # What came before may be the notice of a removed node.
    return {int(serial) for serial in re.findall(rb'object\.serial = "(\d+)"', text)}


def shows(app, serial):
    until = time.monotonic() + 3
    while (now := listed(app)) != {serial}:
        assert time.monotonic() < until, now


def reuse(rig):
    """An app that keeps its connection must not get what later has the number it was granted."""
    helper, stop, node, serial = rig.publish()
    rig.alone()
    app = subprocess.Popen(["/usr/bin/pw-cli", "-r", "share-app"], env=rig.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        rig.grant(rig.client(), node)
        shows(app, serial)
        for _ in range(12):
            stop.sendall(b"x")
            assert helper.wait(timeout=4) == 0
            stop.close()
            helper, stop, now, fresh = rig.publish()
            if now == node:
                break
        assert now == node, "the daemon never reused the number"
        assert fresh != serial and listed(app) == set()
        rig.grant(rig.client(), node)
        shows(app, fresh)
        print("number", node, "came back with serial", fresh, "after", serial, "and only a new grant shows it", flush=True)
        stop.sendall(b"x")
        assert helper.wait(timeout=4) == 0
        stop.close()
    finally:
        app.kill()
        app.communicate()


def main():
    portal = str(Path(sys.argv[1]).resolve(strict=True))
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as folder:
        rig = Rig(Path(folder).resolve(), portal)
        try:
            exercise(rig)
            reuse(rig)
        finally:
            rig.close()
    print("PASS", flush=True)


if __name__ == "__main__":
    main()
