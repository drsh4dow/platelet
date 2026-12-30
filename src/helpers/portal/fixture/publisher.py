"""Run only the portal's synthetic publisher against a private PipeWire daemon."""

import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import time


if not __debug__:
    raise RuntimeError("assertions required")


CONFIG = """
context.properties = {
    core.daemon = true
    core.name = platelet-test
    support.dbus = false
}
context.spa-libs = { support.* = support/libspa-support }
context.modules = [
    { name = libpipewire-module-protocol-native }
    { name = libpipewire-module-client-node }
    { name = libpipewire-module-spa-node-factory }
    { name = libpipewire-module-link-factory }
    { name = libpipewire-module-access }
]
context.objects = [
    { factory = spa-node-factory args = {
        factory.name = support.node.driver
        node.name = Dummy-Driver
        node.group = pipewire.dummy
        priority.driver = 20000
    } }
]
"""


def connect(root, daemon):
    deadline = time.monotonic() + 5
    while daemon.poll() is None and time.monotonic() < deadline:
        peer = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            peer.connect(str(root / "platelet-test"))
            return peer
        except (FileNotFoundError, ConnectionRefusedError):
            peer.close()
            # Bound startup by actual socket readiness and daemon lifetime.
            try:
                daemon.wait(timeout=0.02)
            except subprocess.TimeoutExpired:
                continue
    raise RuntimeError("private daemon failed to listen")


def nodes(env):
    result = subprocess.run(
        ["/usr/bin/pw-dump", "-r", "platelet-test"],
        env=env, capture_output=True, timeout=4, check=True,
    )
    return {
        item["id"]: item["info"]["props"]
        for item in json.loads(result.stdout)
        if item["type"] == "PipeWire:Interface:Node"
    }


def exercise(root, daemon, env, executable, scenario):
    stop, cancel = socket.socketpair()
    with connect(root, daemon) as peer, stop, cancel:
        # Python keeps all other descriptors closed across the exec.
        launch = """
import fcntl,os,sys
fds = [fcntl.fcntl(int(x), fcntl.F_DUPFD_CLOEXEC, 5) for x in sys.argv[2:]]
for dest,fd in enumerate(fds,3):
    os.dup2(fd,dest,inheritable=True)
os.closerange(5,os.sysconf('SC_OPEN_MAX'))
os.execv(sys.argv[1],[sys.argv[1],'--pipewire-fixture'])
"""
        with subprocess.Popen(
            [sys.executable, "-c", launch, executable, str(peer.fileno()), str(cancel.fileno())],
            env=env, pass_fds=(peer.fileno(), cancel.fileno()), stdout=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
        ) as helper:
            peer.close()
            cancel.close()
            try:
                assert select.select([helper.stdout], [], [], 8)[0], "no PAUSED node"
                line = helper.stdout.readline()
                assert line.startswith(b"synthetic node "), (line, helper.poll())
                node = int(line.split()[-1])
                props = nodes(env)[node]
                assert props["media.class"] == "Video/Source"
                libraries = sorted({
                    Path(line.split()[-1]).name
                    for line in Path(f"/proc/{helper.pid}/maps").read_text().splitlines()
                    if "/" in line and ".so" in line
                })
                print("loaded objects", libraries, flush=True)
                assert any(name.startswith("libpipewire-0.3.so.0") for name in libraries)
                print("PAUSED", node, props["media.class"], flush=True)
                if scenario == "daemon loss":
                    daemon.terminate()
                    daemon.wait(timeout=3)
                elif scenario == "control loss":
                    stop.close()
                else:
                    stop.sendall(b"x")
                assert helper.wait(timeout=4) == (0 if scenario == "Stop" else 1)
                assert helper.stdout.read() == b"", "published without a consumer"
                if scenario != "daemon loss":
                    assert node not in nodes(env), "node survived revocation"
                print("terminated after", scenario, flush=True)
            finally:
                if helper.poll() is None:
                    helper.kill()
                helper.wait()


def main():
    executable = str(Path(sys.argv[1]).resolve(strict=True))
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as folder:
        root = Path(folder).resolve()
        assert root.stat().st_mode & 0o777 == 0o700
        env = dict(
            PATH="/usr/bin", LANG="C.UTF-8", HOME=str(root), TMPDIR=str(root),
            XDG_RUNTIME_DIR=str(root), XDG_CONFIG_HOME=str(root), XDG_DATA_HOME=str(root),
            PIPEWIRE_RUNTIME_DIR=str(root), PIPEWIRE_REMOTE="platelet-test",
            DBUS_SESSION_BUS_ADDRESS="unix:path=" + str(root / "no-bus"),
            DBUS_SYSTEM_BUS_ADDRESS="unix:path=" + str(root / "no-system-bus"),
        )
        config = root / "daemon.conf"
        config.write_text(CONFIG)
        with subprocess.Popen(
            ["/usr/bin/pipewire", "-c", str(config)], env=env, cwd=root,
            stdin=subprocess.DEVNULL,
        ) as daemon:
            try:
                for scenario in ("Stop", "control loss", "Stop", "daemon loss"):
                    exercise(root, daemon, env, executable, scenario)
            finally:
                daemon.terminate()
                try:
                    daemon.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    daemon.kill()
                    daemon.wait()


if __name__ == "__main__":
    main()
