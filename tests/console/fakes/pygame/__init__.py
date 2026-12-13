# Minimal fake pygame: presses the buttons listed in $BENCH_BUTTONS and records the texts shown.
import os
import time

KEYDOWN, QUIT = 1, 2
_KEYS = {"UP": "K_UP", "DOWN": "K_DOWN", "LEFT": "K_LEFT", "RIGHT": "K_RIGHT", "A": "K_SPACE", "B": "K_LCTRL",
         "X": "K_LSHIFT", "Y": "K_LALT", "L": "K_e", "R": "K_t", "START": "K_RETURN", "SELECT": "K_RCTRL",
         "MENU": "K_ESCAPE"}
for _i, _name in enumerate(sorted(_KEYS.values())):
    globals()[_name] = 10 + _i
_texts = []
_buttons = os.environ.get("BENCH_BUTTONS", "").split()
_opened = time.time()


class _Event(object):
    type = KEYDOWN

    def __init__(self, button):
        self.key = globals()[_KEYS[button]]


class event(object):
    @staticmethod
    def get():
        if time.time() - _opened < float(os.environ.get("BENCH_WAIT", 0)):
            return []
        if not _buttons:
            raise SystemExit("no button left: the screen is still waiting")
        return [_Event(_buttons.pop(0))]


class _Surface(object):
    def get_width(self):
        return 100

    def blit(self, *args):
        pass

    fill = blit


class _Font(object):
    def render(self, text, antialias, color):
        assert isinstance(text, type(u"")), repr(text)
        _texts.append(text)
        return _Surface()


class font(object):
    Font = staticmethod(lambda name, size: _Font())


class draw(object):
    rect = circle = staticmethod(lambda *args: None)


class display(object):
    _last = None
    set_mode = staticmethod(lambda size: _Surface())

    @staticmethod
    def flip():
        if _texts and _texts[0] != display._last:  # one line per screen
            display._last = _texts[0]
            with open("/events", "a") as f:
                f.write(time.strftime("%H:%M:%S ") + "  screen: " + u" / ".join(_texts[:-1]).encode("utf-8") + "\n")
        del _texts[:]


class mouse(object):
    set_visible = staticmethod(lambda visible: None)


init = quit = lambda: None
