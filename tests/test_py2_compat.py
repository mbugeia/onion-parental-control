import ast
from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1] / "App/OnionParentalControl/parental"
# Onion's Python has hashlib but cannot load it (libssl is missing); hmac and random import it.
FORBIDDEN = {"pathlib", "dataclasses", "typing", "enum", "hashlib", "hmac", "random", "secrets"}


def test_sources_run_on_python_2():
    files = sorted(SOURCES.glob("*.py"))
    assert files
    errors = []
    for f in files:
        source = f.read_text(encoding="utf-8")
        if not source.isascii() and "coding: utf-8" not in source.splitlines()[0]:
            errors.append(f.name + " coding line")
        for n in ast.walk(ast.parse(source)):
            where = "%s:%s" % (f.name, getattr(n, "lineno", "?"))
            if isinstance(n, (ast.JoinedStr, ast.AnnAssign, ast.Nonlocal)):
                errors.append(where + " " + type(n).__name__)
            if isinstance(n, ast.FunctionDef):
                a = n.args
                if n.returns or a.kwonlyargs or any(x.annotation for x in a.args):
                    errors.append(where + " annotation/keyword-only")
            names = []
            if isinstance(n, ast.Import):
                names = [x.name.split(".")[0] for x in n.names]
            elif isinstance(n, ast.ImportFrom) and not n.level:
                names = [(n.module or "").split(".")[0]]
            errors += [where + " import " + x for x in names if x in FORBIDDEN]
    assert not errors
