# Fake game: records the commands it receives and closes on QUIT.
import socket
import sys
import time


def note(text):
    with open("/events", "a") as f:
        f.write(time.strftime("%H:%M:%S ") + text + "\n")


s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("127.0.0.1", 55355))
note("GAME started")
while True:
    command = s.recv(200).decode()
    note("  game receives " + command)
    if command == "QUIT":
        sys.exit(0)
