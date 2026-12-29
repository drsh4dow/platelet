"""Click the root window in an isolated X server and check what xprop selected."""
import ctypes
import os
import socket
import struct
import subprocess
import time

# The test parent owns the listening socket. Refuse any other X display
# before changing properties or sending input, even if invoked by hand.
if os.environ.get("DISPLAY") != ":7" or os.environ.get("PLATELET_X_PARENT") != str(os.getppid()):
    raise RuntimeError("run with tools/test-x11")

x = ctypes.CDLL("libX11.so.6")
xt = ctypes.CDLL("libXtst.so.6")
x.XOpenDisplay.restype = ctypes.c_void_p
display = ctypes.c_void_p(x.XOpenDisplay(None))
if not display:
    raise RuntimeError("private display unavailable")

with socket.fromfd(x.XConnectionNumber(display), socket.AF_UNIX, socket.SOCK_STREAM) as connection:
    credentials = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
    if struct.unpack("3i", credentials)[0] != os.getppid():
        raise RuntimeError("unexpected listener")

subprocess.run(["xprop", "-root", "-f", "PLATELET_CLICK", "8s",
                "-set", "PLATELET_CLICK", "selected"], check=True)
with subprocess.Popen(["xprop", "PLATELET_CLICK"], stdout=subprocess.PIPE) as app:
    try:
        deadline = time.monotonic() + 4
        while app.poll() is None and time.monotonic() < deadline:
            xt.XTestFakeButtonEvent(display, 1, 1, 0)
            xt.XTestFakeButtonEvent(display, 1, 0, 0)
            x.XFlush(display)
            time.sleep(0.05)
        result = app.communicate(timeout=1)[0]
        if app.returncode or result.strip() != b'PLATELET_CLICK(STRING) = "selected"':
            raise RuntimeError((app.returncode, result))
    finally:
        if app.poll() is None:
            app.kill()
x.XCloseDisplay(display)
print("selected")
