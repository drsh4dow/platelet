"""A wireless mouse with a battery, as the kernel shows one. Each line on standard input is its percentage. Without more input it is switched off."""
import os, select, struct, sys

START, OPEN, GET_REPORT, GET_REPORT_REPLY, CREATE, INPUT = 2, 4, 9, 10, 11, 12
# Three buttons and two axes are report 1, the strength of the battery is report 2.
REPORTS = bytes.fromhex(
    "05010902a1010901a10085010509190129031500250195037501810295017505810105010930093115812 57f750895028106c0"
    "05060920150026640075089501850281 02c0".replace(" ", "")
)

f = os.open("/dev/uhid", os.O_RDWR | os.O_CLOEXEC)
os.write(f, struct.pack("<I128s64s64sHHIIII4096s", CREATE, b"Trial wireless mouse", b"trial", b"00:11", len(REPORTS), 3, 0x46D, 0x1234, 0, 0, REPORTS))
level = int(sys.stdin.readline())


def report():
    return bytes((2, level))


while True:
    for ready in select.select([f, 0], [], [])[0]:
        if ready == f:
            event = os.read(f, 4380)
            kind, number = struct.unpack_from("<II", event)
            if kind == GET_REPORT:
                os.write(f, struct.pack("<IIHH4096s", GET_REPORT_REPLY, number, 0, 2, report()))
            elif kind in (START, OPEN):
                os.write(f, struct.pack("<IH4096s", INPUT, 2, report()))
        else:
            line = os.read(0, 16)
            if not line:
                sys.exit()
            level = int(line)
            os.write(f, struct.pack("<IH4096s", INPUT, 2, report()))
