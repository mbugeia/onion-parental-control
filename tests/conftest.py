import pytest


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path_factory):
    """English texts, and never the real screen or files of this computer."""
    from parental import i18n, system
    monkeypatch.setattr(system, "FRAMEBUFFER", "/nonexistent/fb0")
    monkeypatch.setattr(system, "LOG", str(tmp_path_factory.mktemp("log") / "test.log"))
    i18n.load("en")
