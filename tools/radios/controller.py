#!/usr/bin/env python3
"""Two Bluetooth Low Energy controllers that hear each other, for bluetooth-trial.sh in a virtual machine.

Each is a client of /dev/vhci, so the kernel and bluetoothd treat it as hardware. It does what the trial needs: set up,
advertise, scan, connect, encrypt, exchange data. The second one can go silent, which is a device that is turned off:

    controller.py /path/to/control      then write "silent" or "heard" to that pipe
"""
import errno, os, selectors, struct, sys, time

COMMAND, DATA, EVENT, VENDOR = 1, 2, 4, 0xFF
ADDRESSES = [bytes.fromhex(a)[::-1] for a in ("00aa01000001", "00aa01000002")]
HANDLE = 0x0040


class Controller:
    def __init__(self, address):
        self.fd = os.open("/dev/vhci", os.O_RDWR | os.O_NONBLOCK)
        os.write(self.fd, bytes([VENDOR, 0]))
        self.address, self.peer, self.silent = address, None, False
        self.reset()

    def reset(self):
        self.advertising = self.scanning = self.connecting = self.connected = False
        self.data = self.answer = b""
        self.kind, self.random, self.own, self.next = 0, bytes(6), 0, 0.0
        self.wanted = self.waiting = None

    def send(self, packet):
        try:
            os.write(self.fd, packet)
        except OSError as e:
            # The kernel takes nothing for a controller that is down.
            if e.errno not in (errno.EAGAIN, errno.ENODEV, errno.ENXIO):
                raise

    def event(self, code, body):
        self.send(bytes([EVENT, code, len(body)]) + body)

    def le(self, sub, body):
        self.event(0x3E, bytes([sub]) + body)

    def done(self, op, body=b"\0"):
        self.event(0x0E, struct.pack("<BH", 1, op) + body)

    def accepted(self, op, status=0):
        self.event(0x0F, struct.pack("<BBH", status, 1, op))

    def name(self):
        """The address that it uses in the air."""
        return (1, self.random) if self.own & 1 else (0, self.address)

    def read(self):
        try:
            packet = os.read(self.fd, 4096)
        except BlockingIOError:
            return
        if packet[:1] == bytes([COMMAND]):
            op, _ = struct.unpack_from("<HB", packet, 1)
            self.command(op, packet[4:])
        elif packet[:1] == bytes([DATA]):
            self.pass_on(packet)

    def pass_on(self, packet):
        handle, size = struct.unpack_from("<HH", packet, 1)
        self.event(0x13, struct.pack("<BHH", 1, handle & 0xFFF, 1))
        if self.connected and not self.peer.silent and not self.silent:
            # What starts a message is marked in another way on arrival.
            flag = 2 if handle >> 12 & 3 == 0 else handle >> 12 & 3
            self.peer.send(struct.pack("<BHH", DATA, HANDLE | flag << 12, size) + packet[5:])

    def command(self, op, body):
        ready = {
            0x1001: bytes([0, 0x0D]) + struct.pack("<HBHH", 1, 0x0D, 0xFFFF, 1),  # version 5.4
            0x1003: bytes([0, 0, 0, 0, 0, 0x60, 0, 0, 0]),  # no classic Bluetooth, but Low Energy
            0x1005: struct.pack("<BHBHH", 0, 251, 0, 8, 0),
            0x1009: b"\0" + self.address,
            0x2002: struct.pack("<BHB", 0, 251, 8),
            0x2003: b"\0" + bytes([0x01, 0, 0, 0, 0, 0, 0, 0]),  # encryption
            0x2007: b"\0\0",
            0x200F: b"\0\x08",
            0x201C: b"\0" + bytes([0xFF, 0xFF, 0xFF, 0x03, 0, 0, 0, 0]),
            0x0C14: b"\0" + b"trial".ljust(248, b"\0"),
            0x0C23: b"\0" + bytes(3),
            0x0C25: b"\0" + bytes(2),
        }
        if op == 0x0C03:
            self.hang_up(0x08)
            self.reset()
            self.done(op)
        elif op == 0x1002:
            self.done(op, b"\0" + bytes(64))
        elif op == 0x1004:
            self.done(op, bytes([0, body[0] if body else 0, 0]) + bytes([0, 0, 0, 0, 0x60, 0, 0, 0]))
        elif op in ready:
            self.done(op, ready[op])
        elif op == 0x2018:
            self.done(op, b"\0" + os.urandom(8))
        elif op == 0x2017:
            self.done(op, b"\0" + encrypt(body[:16], body[16:32]))
        elif op == 0x2005:
            self.random = body[:6]
            self.done(op)
        elif op == 0x2006:
            self.kind, self.own = body[4], body[5]
            self.done(op)
        elif op == 0x2008:
            self.data = body[1:1 + body[0]]
            self.done(op)
        elif op == 0x2009:
            self.answer = body[1:1 + body[0]]
            self.done(op)
        elif op == 0x200A:
            self.advertising = body[0] == 1
            self.done(op)
        elif op == 0x200B:
            self.done(op)
        elif op == 0x200C:
            self.scanning, self.next = body[0] == 1, 0.0
            self.done(op)
        elif op == 0x200D:
            self.wanted, self.own = (body[4], body[5], body[6:12]), body[12]
            self.connecting = True
            self.accepted(op)
        elif op == 0x200E:
            self.done(op, b"\0" if self.connecting else b"\x0c")
            if self.connecting:
                self.connecting = False
                self.le(0x01, struct.pack("<BHBB6sHHHB", 0x02, 0, 0, 0, bytes(6), 0, 0, 0, 0))
        elif op == 0x0406:
            self.accepted(op, 0 if self.connected else 0x02)
            self.hang_up(0x16)
        elif op == 0x2016:
            self.accepted(op)
            self.le(0x04, struct.pack("<BH", 0, HANDLE) + bytes([1, 0, 0, 0, 0, 0, 0, 0]))
        elif op == 0x2019:
            self.accepted(op)
            self.waiting = body[12:28]
            self.peer.le(0x05, struct.pack("<H", HANDLE) + body[2:12])
        elif op in (0x201A, 0x201B):
            self.done(op, b"\0" + body[:2])
            same = op == 0x201A and self.peer.waiting == body[2:18]
            for c in (self, self.peer):
                c.event(0x08, struct.pack("<BHB", 0 if same else 0x06, HANDLE, 1 if same else 0))
            self.peer.waiting = None
        elif op == 0x2013:
            self.accepted(op)
            self.le(0x03, struct.pack("<BHHHH", 0, HANDLE, 24, 0, 500))
        elif op == 0x041D:
            self.accepted(op)
            self.event(0x0C, struct.pack("<BHBHH", 0, HANDLE, 0x0D, 0xFFFF, 1))
        elif op >> 10 in (3, 4, 8) or op == 0x080F:
            self.done(op, b"\0" + bytes(8) if op >> 10 == 4 else b"\0")
        else:
            self.accepted(op, 0x01)

    def hang_up(self, reason):
        if not self.connected:
            return
        for c, why in ((self, reason), (self.peer, 0x13 if reason == 0x16 else reason)):
            c.connected = False
            c.event(0x05, struct.pack("<BHB", 0, HANDLE, why))

    def turn(self):
        """What is in the air a few times a second."""
        near = self.peer
        if self.connected or not near.advertising or near.silent or near.connected:
            return
        kind, address = near.name()
        if self.scanning and time.monotonic() >= self.next:
            self.next = time.monotonic() + 0.5
            for sort, data in ((near.kind, near.data), (4, near.answer)):
                self.le(0x02, struct.pack("<BBB6sB", 1, sort, kind, address, len(data)) + data + b"\xc8")
        if self.connecting and (self.wanted[0] == 1 or self.wanted[2] == address):
            self.connecting = near.advertising = False
            self.connected = near.connected = True
            mine, mine_address = self.name()
            for c, role, other, at in ((self, 0, kind, address), (near, 1, mine, mine_address)):
                c.le(0x01, struct.pack("<BHBB6sHHHB", 0, HANDLE, role, other, at, 24, 0, 500, 0))


def encrypt(key, text):
    """AES-128 of one block, both with the last byte first, by the kernel."""
    import socket
    with socket.socket(socket.AF_ALG, socket.SOCK_SEQPACKET) as s:
        s.bind(("skcipher", "ecb(aes)"))
        s.setsockopt(socket.SOL_ALG, socket.ALG_SET_KEY, key[::-1])
        o, _ = s.accept()
        with o:
            o.sendmsg_afalg([text[::-1]], op=socket.ALG_OP_ENCRYPT)
            return o.recv(16)[::-1]


def main():
    both = [Controller(a) for a in ADDRESSES]
    both[0].peer, both[1].peer = both[1], both[0]
    control = os.open(sys.argv[1], os.O_RDWR | os.O_NONBLOCK)
    wait = selectors.DefaultSelector()
    for c in both:
        wait.register(c.fd, selectors.EVENT_READ, c.read)
    wait.register(control, selectors.EVENT_READ, None)
    print("ready", flush=True)
    while True:
        for key, _ in wait.select(0.1):
            if key.data:
                key.data()
                continue
            for word in os.read(control, 256).decode().split():
                both[1].silent = word == "silent"
                if both[1].silent:
                    both[1].hang_up(0x08)
        for c in both:
            c.turn()


main()
