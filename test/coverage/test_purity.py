import json
import sys
from pathlib import Path

import pytest
from more_itertools import consume
from typer.testing import CliRunner

from predicate import exercise
from predicate.coverage import purity
from predicate.coverage.__main__ import app
from predicate.coverage.purity import _package_name, analyze, count_flaky, summarize, summarize_exercise

SOURCE = """
import random

def pure(x):
    return x

def impure(x):
    return x + random.random()

def _private(x):
    print(x)
"""


def test_analyze(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)
    (tmp_path / "broken.py").write_text("import does_not_exist")

    modules = analyze(tmp_path)

    assert summarize(modules) == {"total": 2, "pure": 1, "impure": 1}
    by_file = {m["file_name"]: m for m in modules}
    assert [(f["name"], f["pure"]) for f in by_file["mod.py"]["functions"]] == [("pure", True), ("impure", False)]
    assert "ModuleNotFoundError" in by_file["broken.py"]["error"]


def test_cli_summary_and_snapshot(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)
    snapshot = tmp_path / "snapshot.json"

    result = CliRunner().invoke(app, [str(tmp_path / "mod.py"), "-o", str(snapshot)])

    assert result.exit_code == 0
    assert "1/2 public functions pure (50%)" in result.output
    assert "impure: IMPURE" in result.output
    functions = json.loads(snapshot.read_text())[0]["functions"]
    assert functions[0] == {"name": "pure", "line": 4, "pure": True}
    assert functions[1] == {
        "name": "impure",
        "line": 7,
        "pure": False,
        "category": "randomness",
        "reason": "calls random.random (mod.py:8)",
    }


EXERCISE_SOURCE = """
import os

def add(x: int, y: int) -> int:
    return x + y

def wrong_return(x: int) -> int:
    return str(x)

def unannotated(x):
    return x

def raises(x: int) -> int:
    raise ValueError(x)

def writes_file(x: int) -> int:
    with open("sandbox_test_output.txt", "w") as f:
        f.write("hello")
    return x

def deletes_file(x: int) -> int:
    os.remove("PATH")
    return x

def swallows_violation(x: int) -> int:
    try:
        os.remove("PATH")
    except BaseException:
        pass
    return x

async def async_add(x: int) -> int:
    return x

def hangs(x: int) -> int:
    while True:
        pass

def exits(x: int) -> int:
    os._exit(3)
"""


def test_exercise_sandboxed(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    (tmp_path / "mod.py").write_text(EXERCISE_SOURCE.replace("PATH", str(victim)))

    modules = analyze(tmp_path / "mod.py", exercise=True, calls=3, timeout=5, runs=1)

    status = {f["name"]: f["exercise"]["status"] for f in modules[0]["functions"]}
    assert status == {
        "add": "ok",
        "wrong_return": "failed",
        "unannotated": "not-exercisable",
        "raises": "failed",
        "writes_file": "blocked",
        "deletes_file": "blocked",
        "swallows_violation": "blocked",
        "async_add": "ok",
        "hangs": "timeout",
        "exits": "crashed",
    }
    assert victim.read_text() == "precious"
    assert not list(tmp_path.glob("sandbox_test_output.txt"))
    assert not list(Path.cwd().glob("sandbox_test_output.txt"))
    assert summarize_exercise(modules)["blocked"] == 3


def test_exercise_reports_progress(tmp_path):
    (tmp_path / "mod.py").write_text(EXERCISE_SOURCE.split("def wrong_return")[0])
    calls = []

    analyze(
        tmp_path / "mod.py", exercise=True, calls=2, runs=1, progress=lambda done, total: calls.append((done, total))
    )

    assert calls == [(1, 1)]


@pytest.mark.parametrize("tty, expected", [(True, True), (False, False)])
def test_cli_progress_only_on_tty(monkeypatch, tmp_path, tty, expected):
    (tmp_path / "mod.py").write_text(EXERCISE_SOURCE.split("def wrong_return")[0])
    monkeypatch.setattr("predicate.coverage.__main__._stderr_is_tty", lambda: tty)

    result = CliRunner().invoke(app, [str(tmp_path / "mod.py"), "--exercise", "-n", "2", "--runs", "1"])

    assert ("exercised 1/1" in result.output) is expected


@pytest.mark.parametrize("allow, status", [(False, "blocked"), (True, "ok")])
def test_exercise_import_time_side_effects(tmp_path, allow, status):
    (tmp_path / "mod.py").write_text(
        "import subprocess\nsubprocess.run(['true'])\n\ndef add(x: int) -> int:\n    return x\n"
    )

    modules = analyze(tmp_path / "mod.py", exercise=True, calls=2, timeout=5, runs=1, allow_import_side_effects=allow)

    assert modules[0]["functions"][0]["exercise"]["status"] == status


def test_cli_allow_import_side_effects_needs_exercise(tmp_path):
    (tmp_path / "mod.py").write_text("def add(x: int) -> int:\n    return x\n")

    result = CliRunner().invoke(app, [str(tmp_path / "mod.py"), "--allow-import-side-effects"])

    assert result.exit_code != 0


def test_cli_exercise(tmp_path):
    (tmp_path / "mod.py").write_text(EXERCISE_SOURCE.split("def hangs")[0])

    result = CliRunner().invoke(app, [str(tmp_path / "mod.py"), "--exercise", "-n", "2", "--runs", "1"])

    assert result.exit_code == 0
    assert "add: pure, exercise: ok" in result.output
    assert "security boundary" in result.output


def test_flaky(monkeypatch, tmp_path):
    outcomes = iter(["ok", "failed", "ok", "ok", "ok", "ok"])
    monkeypatch.setattr(
        "predicate.coverage.purity.exercise_sandboxed",
        lambda *args: {"status": next(outcomes), "detail": "boom"},
    )
    (tmp_path / "mod.py").write_text("def f(x: int) -> int:\n    return x\n\ndef g(x: int) -> int:\n    return x\n")

    modules = analyze(tmp_path / "mod.py", exercise=True, jobs=1, runs=3)

    f, g = (fn["exercise"] for fn in modules[0]["functions"])
    assert f == {"status": "failed", "detail": "boom", "runs": 3, "flaky": True, "statuses": {"ok": 2, "failed": 1}}
    assert g["flaky"] is False
    assert g["statuses"] == {"ok": 3}
    assert count_flaky(modules) == 1


def test_cli_failed_only(tmp_path):
    (tmp_path / "mod.py").write_text(EXERCISE_SOURCE.replace("PATH", str(tmp_path / "x")).split("def hangs")[0])
    snapshot = tmp_path / "snapshot.json"

    result = CliRunner().invoke(
        app, [str(tmp_path / "mod.py"), "--exercise", "--failed", "--runs", "1", "-o", str(snapshot)]
    )

    assert result.exit_code == 0
    names = [f["name"] for f in json.loads(snapshot.read_text())[0]["functions"]]
    assert names == ["wrong_return", "raises", "writes_file", "deletes_file", "swallows_violation"]
    assert "add:" not in result.output
    assert "exercise: {" in result.output  # the totals still cover every function


def test_cli_failed_needs_exercise(tmp_path):
    (tmp_path / "mod.py").write_text("def f(x: int) -> int:\n    return x\n")

    assert CliRunner().invoke(app, [str(tmp_path / "mod.py"), "--failed"]).exit_code != 0


def test_exercise_detects_mutated_arguments(tmp_path):
    (tmp_path / "mod.py").write_text(
        "def append(lst: list[int], x: int) -> None:\n    lst.append(x)\n\n\n"
        "def concat(lst: list[int], x: int) -> list[int]:\n    return [*lst, x]\n"
    )

    modules = analyze(tmp_path / "mod.py", exercise=True, calls=5, timeout=5, runs=1)

    exercise = {f["name"]: f["exercise"] for f in modules[0]["functions"]}
    assert exercise["append"] == exercise["append"] | {"status": "mutates-args", "detail": "mutates lst"}
    assert exercise["concat"]["status"] == "ok"


def test_exercise_arguments_that_cannot_be_copied(tmp_path):
    (tmp_path / "mod.py").write_text(
        "from collections.abc import AsyncIterable\n\n\n"
        "async def first(values: AsyncIterable[int]) -> int | None:\n"
        "    async for value in values:\n        return value\n    return None\n"
    )

    modules = analyze(tmp_path / "mod.py", exercise=True, calls=5, timeout=5, runs=1)

    assert modules[0]["functions"][0]["exercise"]["status"] == "ok"


def test_exercise_function_with_a_parameter_named_old(tmp_path):
    (tmp_path / "mod.py").write_text(
        "def replace(s: str, old: str, new: str) -> str:\n    return s.replace(old, new)\n"
    )

    modules = analyze(tmp_path / "mod.py", exercise=True, calls=5, timeout=5, runs=1)

    assert modules[0]["functions"][0]["exercise"]["status"] == "ok"


def test_exercise_importing_ctypes_is_not_blocked_but_loading_a_library_is(tmp_path):
    (tmp_path / "mod.py").write_text(
        "def imports_ctypes(x: int) -> int:\n    import ctypes\n\n    return x + ctypes.sizeof(ctypes.c_int)\n\n\n"
        "def loads_library(x: int) -> int:\n    import ctypes\n\n    ctypes.CDLL('libc.so.6')\n    return x\n"
    )

    modules = analyze(tmp_path / "mod.py", exercise=True, calls=3, timeout=5, runs=1)

    exercise = {f["name"]: f["exercise"]["status"] for f in modules[0]["functions"]}
    assert exercise == {"imports_ctypes": "ok", "loads_library": "blocked"}


@pytest.mark.parametrize("attempt", range(3))  # repeated: one draw of generated modules could be lucky
@pytest.mark.parametrize("name", ["summarize", "summarize_exercise", "count_flaky", "failed_only"])
def test_report_functions_are_exercisable(name, attempt):
    # the modules are typed as ModuleInfo, so exercise draws no dict without "functions"
    consume(exercise(getattr(purity, name), None, 20))


def test_exclude_tests_by_default_and_by_glob(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)
    (tmp_path / "other.py").write_text(SOURCE)
    (tmp_path / "test_mod.py").write_text(SOURCE)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "helper.py").write_text(SOURCE)

    def names(modules):
        return sorted(m["file_name"] for m in modules)

    assert names(analyze(tmp_path)) == ["mod.py", "other.py"]
    assert names(analyze(tmp_path, exclude=["other.py"])) == ["helper.py", "mod.py", "test_mod.py"]
    assert names(analyze(tmp_path / "test_mod.py")) == ["test_mod.py"]  # an explicit file is never excluded


def test_cli_min_pure_gate(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)  # 50% pure
    runner = CliRunner()

    assert runner.invoke(app, [str(tmp_path / "mod.py"), "--min-pure", "50"]).exit_code == 0
    failing = runner.invoke(app, [str(tmp_path / "mod.py"), "--min-pure", "51"])

    assert failing.exit_code == 1
    assert "FAIL: 50.0% pure, below --min-pure 51.0" in failing.output


def test_cli_min_exercisable_gate(tmp_path):
    (tmp_path / "mod.py").write_text("def ok(x: int) -> int:\n    return x\n\ndef untyped(x, *args):\n    return x\n")
    base = [str(tmp_path / "mod.py"), "--exercise", "-n", "2", "--runs", "1"]
    runner = CliRunner()

    assert runner.invoke(app, [*base, "--min-exercisable", "50"]).exit_code == 0
    failing = runner.invoke(app, [*base, "--min-exercisable", "51"])

    assert failing.exit_code == 1
    assert "below --min-exercisable" in failing.output


def test_cli_min_exercisable_needs_exercise(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)

    assert CliRunner().invoke(app, [str(tmp_path / "mod.py"), "--min-exercisable", "50"]).exit_code != 0


def test_cli_json(tmp_path):
    (tmp_path / "mod.py").write_text(SOURCE)

    result = CliRunner().invoke(app, [str(tmp_path / "mod.py"), "--json"])

    report = json.loads(result.output)
    assert report["summary"] == {"total": 2, "pure": 1, "impure": 1, "pure_percentage": 50.0}
    assert [f["name"] for f in report["modules"][0]["functions"]] == ["pure", "impure"]


def test_cli_by_package(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "mod.py").write_text(SOURCE)
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "mod.py").write_text("def pure(x):\n    return x\n")

    result = CliRunner().invoke(app, [str(tmp_path)])

    lines = result.output.splitlines()
    assert lines.index(f"  {tmp_path / 'a'}: 1/2 pure") < lines.index(f"  {tmp_path / 'b'}: 1/1 pure")


@pytest.fixture
def create_files(tmp_path):
    def create(*names):
        for name in names:
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text("")

    return create


@pytest.mark.parametrize(
    "files, target, expected, root",
    [
        pytest.param(["pkg/__init__.py", "pkg/mod.py"], "pkg/mod.py", "pkg.mod", "", id="module"),
        pytest.param(
            ["pkg/__init__.py", "pkg/sub/__init__.py", "pkg/sub/mod.py"],
            "pkg/sub/mod.py",
            "pkg.sub.mod",
            "",
            id="subpackage",
        ),
        pytest.param(["pkg/__init__.py"], "pkg/__init__.py", "pkg", "", id="init"),
        pytest.param(["pkg/__init__.py", "pkg/ns/mod.py"], "pkg/ns/mod.py", "pkg.ns.mod", "", id="namespace"),
        pytest.param(
            ["pkg/__init__.py", "pkg/ns/inner/mod.py"],
            "pkg/ns/inner/mod.py",
            "pkg.ns.inner.mod",
            "",
            id="nested namespace",
        ),
        pytest.param(
            ["pkg/__init__.py", "pkg/a/b/__init__.py", "pkg/a/b/mod.py"],
            "pkg/a/b/mod.py",
            "b.mod",
            "pkg/a",
            id="package below a namespace",
        ),
    ],
)
def test_package_name(tmp_path, create_files, files, target, expected, root):
    create_files(*files)

    found_root, name = _package_name(tmp_path / target)

    assert name == expected
    # the root is what has to be on sys.path for the dotted name to import
    assert found_root == (tmp_path / root).resolve()


@pytest.mark.parametrize(
    "files, target",
    [
        pytest.param(["script.py"], "script.py", id="script"),
        pytest.param(["dir/script.py"], "dir/script.py", id="script in a directory"),
    ],
)
def test_package_name_of_a_script_is_none(tmp_path, create_files, files, target):
    create_files(*files)

    assert _package_name(tmp_path / target) is None


def test_analyze_module_in_a_namespace_package(tmp_path, monkeypatch):
    # api_v1 and endpoints have no __init__.py, like ipam/api/api_v1/endpoints: the module is still ipam.api.....
    monkeypatch.setattr(sys, "path", list(sys.path))  # analyze puts the package root on sys.path: undo that afterwards
    package = tmp_path / "nspkg_for_purity_test"
    (package / "api_v1" / "endpoints").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "helpers.py").write_text("def double(x):\n    return x * 2\n")
    (package / "api_v1" / "endpoints" / "address.py").write_text(
        "from nspkg_for_purity_test.helpers import double\n\n\ndef quadruple(x):\n    return double(double(x))\n"
    )

    modules = analyze(package / "api_v1")

    assert "error" not in modules[0]
    assert [f["name"] for f in modules[0]["functions"]] == ["quadruple"]
