"""Lets the headless script wait for one step of the controller: step.py SOCKET STEP."""
import socket, sys

with socket.socket(socket.AF_UNIX) as peer:
    peer.connect(sys.argv[1])
    peer.sendall(sys.argv[2].encode())
    peer.shutdown(socket.SHUT_WR)
    sys.exit(peer.recv(16) != b"passed")
