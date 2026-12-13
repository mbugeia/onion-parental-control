import json
import subprocess
from pathlib import Path

import pytest

from parental import system

APP = Path(__file__).resolve().parents[1] / "App/OnionParentalControl"
SCRIPTS = sorted(APP.glob("*.sh"))


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_shell_syntax(script):
    subprocess.check_call(["sh", "-n", str(script)])
    assert b"\r" not in script.read_bytes()


@pytest.mark.parametrize("name", ["launch.sh", "lock.sh", "startup.sh"])
def test_onion_never_sees_an_error(name):  # it reports a status above 127 as a fatal error
    assert (APP / name).read_text().rstrip().endswith("exit 0")


def test_paths_agree():
    assert Path(system.APP).name == APP.name
    for name in ("env.sh", "launch.sh", "lock.sh", "monitor.sh", "startup.sh"):
        assert system.APP in (APP / name).read_text()
    log = "/logs/onion-parental-control.log"  # system.LOG is replaced during the tests
    assert log in (APP / "env.sh").read_text() and log in (APP / "parental/system.py").read_text()


def test_app_entry():
    config = json.loads((APP / "config.json").read_text())
    assert config["launch"] == "launch.sh" and config["label"] == "Parental control"
