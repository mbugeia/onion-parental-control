import socket

from parental import retroarch


def test_commands_are_sent_over_udp():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    s.settimeout(2)
    port = s.getsockname()[1]
    assert retroarch.send(u"SHOW_MSG Écran", port=port)
    assert s.recv(200) == u"SHOW_MSG Écran".encode("utf-8")
    assert retroarch.quit(port=port)
    assert s.recv(200) == b"QUIT"
    s.close()


def test_failure_does_not_raise():
    assert retroarch.send("QUIT", host="256.0.0.1") is False
