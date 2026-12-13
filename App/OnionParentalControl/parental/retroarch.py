# -*- coding: utf-8 -*-
"""RetroArch network commands (network_cmd_enable = "true", UDP 55355)."""
import socket

HOST, PORT = "127.0.0.1", 55355


def send(command, host=HOST, port=PORT):
    """Send a command; return False on failure, never raise."""
    if not isinstance(command, bytes):
        command = command.encode("utf-8")
    s = None
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.sendto(command, (host, port))
        return True
    except (socket.error, OSError, ValueError, UnicodeError):
        return False
    finally:
        if s is not None:
            s.close()


def quit(host=HOST, port=PORT):
    return send("QUIT", host, port)
