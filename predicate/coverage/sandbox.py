"""Exercise a function in a sandboxed subprocess, so that generated inputs can't cause lasting side effects.

The worker (run with `python -I -m predicate.coverage.sandbox FILE NAME CALLS`) installs an audit hook that blocks file
writes and deletes, spawning processes and network access before it loads the module. It runs in an empty temporary
directory with a minimal environment, and the parent kills it after a timeout.

ponytail: an audit hook is a guard against accidents, not a security boundary (ctypes or a C extension can bypass it).
Add OS-level isolation (sandbox-exec, bwrap, a container) if untrusted code must be exercised.
"""

from __future__ import annotations

import asyncio
import copy
import inspect
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # the worker imports predicate only after installing the audit hook
    from predicate.spec.spec import Spec

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC
_BLOCKED_EVENTS = {
    "os.chmod", "os.chown", "os.chdir", "os.chroot", "os.kill", "os.killpg", "os.link", "os.mkdir", "os.putenv",
    "os.remove", "os.removexattr", "os.rename", "os.rmdir", "os.setxattr", "os.symlink", "os.system", "os.truncate",
    "os.unsetenv", "os.utime", "os.startfile", "pty.spawn", "sqlite3.connect", "tempfile.mkdtemp", "tempfile.mkstemp",
    "webbrowser.open", "urllib.Request",
}  # fmt: skip
_BLOCKED_PREFIXES = ("os.exec", "os.fork", "os.posix_spawn", "os.spawn", "shutil.", "socket.", "subprocess.", "ctypes.")
_RESULT_LIMIT = 500


class SandboxViolation(
    BaseException
):  # BaseException: the function under test can't swallow it with `except Exception`
    """Raised by the audit hook when the function tries something that isn't allowed."""


def _is_blocked(event: str, args: tuple[Any, ...]) -> bool:
    if event == "ctypes.dlopen" and args[0] is None:
        return False  # importing ctypes opens the running program itself; loading a named library stays blocked
    # creating a socket is harmless (asyncio does it for its event loop), using one is not
    return event in _BLOCKED_EVENTS or (event.startswith(_BLOCKED_PREFIXES) and event != "socket.__new__")


def _violation(event: str, args: tuple[Any, ...]) -> str | None:
    if event == "open":
        path, mode, flags = args
        writes = bool(set(mode or "") & set("wax+")) or bool((flags or 0) & _WRITE_FLAGS)
        return f"open {path} for writing" if writes and str(path) != os.devnull else None
    return f"{event} {args[:2]}"[:_RESULT_LIMIT] if _is_blocked(event, args) else None


def _install_audit_hook() -> list[str]:
    """Install the hook; the returned list is filled with a reason for every violation it blocks."""
    violations: list[str] = []

    def hook(event: str, args: tuple[Any, ...]) -> None:
        if reason := _violation(event, args):
            violations.append(reason)
            raise SandboxViolation(reason)

    sys.addaudithook(hook)
    return violations


def _same(before: Any, after: Any) -> bool:
    # ponytail: == then repr without addresses, so a deep copy of an object without __eq__ counts as unchanged
    return bool(before == after) or _without_addresses(before) == _without_addresses(after)


def _without_addresses(value: Any) -> str:
    return re.sub(r"0x[0-9a-f]+", "0x", repr(value))


def _snapshot(value: Any) -> Any:
    try:
        return copy.deepcopy(value)
    except TypeError:  # generators, locks, modules...: can't be copied, so a mutation can't be detected either
        return value


def _with_mutation_check(spec: Spec) -> tuple[Spec, list[str]]:
    """Add a snapshot of deep-copied arguments (#238) and a `fn` that records the arguments the call changed.

    Returns the new spec and the list that `fn` fills with the names of the mutated arguments.
    """
    mutated: list[str] = []

    def unchanged(old: Mapping[str, Any] | None = None, **current: Any) -> bool:  # no arguments: no snapshot, no old
        mutated.extend(k for k, v in (old or {}).items() if not _same(v, current[k]))
        return True

    return spec | {"snapshot": dict.fromkeys(spec["args"], _snapshot), "fn": unchanged}, mutated


async def _consume_async(results: Any) -> int:
    return len([item async for item in results])


def _exercise(fn: Callable[..., Any], calls: int) -> dict[str, Any]:
    from predicate.result import Error, Ok
    from predicate.spec.exercise import exercise
    from predicate.spec.exercise_function import get_spec_from_function_annotation

    match get_spec_from_function_annotation(fn):
        case Error(error):
            return {"status": "not-exercisable", "detail": str(error)}
        case Ok(spec):
            pass
    # `old` is reserved for the snapshot, so a function with such a parameter can't have its mutations detected
    checked, mutated = (spec, []) if "old" in inspect.signature(fn).parameters else _with_mutation_check(spec)
    results = exercise(fn, checked, calls)
    count = asyncio.run(_consume_async(results)) if hasattr(results, "__aiter__") else len(list(results))
    if mutated:
        return {"status": "mutates-args", "detail": f"mutates {', '.join(sorted(set(mutated)))}"}
    return {"status": "ok", "calls": count}


def _load(file: str, name: str) -> Callable[..., Any]:
    from predicate.coverage.purity import load_module
    from predicate.result import unwrap

    return getattr(unwrap(load_module(Path(file))), name)  # type: ignore[no-any-return]


def _worker(file: str, name: str, calls: int, allow_import_side_effects: bool) -> None:
    sys.dont_write_bytecode = True
    real_stdout = sys.stdout
    violations: list[str] = []
    sys.stdout = sys.stderr = io.StringIO()  # whatever the function prints must not corrupt the result
    try:
        if allow_import_side_effects:  # import first: only the exercised calls are guarded
            fn = _load(file, name)
            violations = _install_audit_hook()
        else:
            violations = _install_audit_hook()
            fn = _load(file, name)
        result = _exercise(fn, calls)
    except BaseException as e:  # noqa: BLE001 - anything the function under test raises is a finding
        result = {"status": "failed", "detail": f"{type(e).__name__}: {e}"[:_RESULT_LIMIT]}
    if violations:  # also when the function swallowed the SandboxViolation
        result = {"status": "blocked", "detail": "; ".join(violations[:3])[:_RESULT_LIMIT]}
    print(json.dumps(result), file=real_stdout)


def exercise_sandboxed(
    file: Path, name: str, calls: int = 10, timeout: float = 10.0, allow_import_side_effects: bool = False
) -> dict[str, Any]:
    """Exercise file's function `name` with `calls` generated inputs. Returns a dict with status and detail/calls.

    The import of the module is guarded too, unless allow_import_side_effects: then only the calls are.

    Status is one of: ok, failed, mutates-args (changed an argument), blocked (tried a forbidden side effect), not-exercisable, timeout or crashed.
    """
    with tempfile.TemporaryDirectory() as cwd:
        env = {"PATH": os.environ.get("PATH", ""), "HOME": cwd, "LANG": "C.UTF-8"}
        command = [sys.executable, "-I", "-m", "predicate.coverage.sandbox", str(file.resolve()), name, str(calls)]
        command.append(str(int(allow_import_side_effects)))
        try:
            process = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)  # noqa: S603
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "detail": f"no result within {timeout}s"}
    try:
        return json.loads(process.stdout.strip().splitlines()[-1])  # type: ignore[no-any-return]
    except (IndexError, json.JSONDecodeError):
        detail = f"exit code {process.returncode}: {process.stderr.strip()[-200:]}"
        return {"status": "crashed", "detail": detail}


if __name__ == "__main__":
    _worker(sys.argv[1], sys.argv[2], int(sys.argv[3]), bool(int(sys.argv[4])))
