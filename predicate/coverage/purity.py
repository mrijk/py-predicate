import importlib.util
import inspect
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from fnmatch import fnmatch
from pathlib import Path
from types import FunctionType, ModuleType
from typing import Annotated, NotRequired, Required, TypedDict, cast

from more_itertools import takewhile_inclusive

from predicate.coverage.sandbox import exercise_sandboxed
from predicate.ge_predicate import ge_p
from predicate.is_pure_predicate import find_impurity
from predicate.result import Error, Ok, Result


class ExerciseResult(TypedDict, total=False):
    """What exercising a function gives: see predicate.coverage.sandbox, plus how often it was repeated."""

    status: Required[str]
    detail: str
    calls: int
    runs: int
    flaky: bool
    statuses: dict[str, int]


class FunctionInfo(TypedDict):
    """A public function and whether it is pure, with the exercise result when it was exercised."""

    name: str
    line: int
    pure: bool
    category: NotRequired[str]
    reason: NotRequired[str]
    exercise: NotRequired[ExerciseResult]


class ModuleInfo(TypedDict):
    """A module and its public functions; error is set when the module could not be imported."""

    path: str
    file_name: str
    functions: list[FunctionInfo]
    error: NotRequired[str]


# Matched against the file name and against the path with a leading slash, so "*/test/*" also catches "test/x.py"
DEFAULT_EXCLUDE = ("test_*.py", "*_test.py", "conftest.py", "*/test/*", "*/tests/*")


def _excluded(file: Path, patterns: tuple[str, ...] | list[str]) -> bool:
    return any(fnmatch(file.name, p) or fnmatch(f"/{file.as_posix()}", p) for p in patterns)


def _package_name(file: Path) -> tuple[Path, str] | None:
    """Return (root directory, dotted module name) if file lives in a package, otherwise None.

    Directories without an __init__.py (namespace packages) between the file and a package belong to its name:
    foobar/api/api_v1/endpoints/address.py is foobar.api.api_v1.endpoints.address when api_v1 has no __init__.py.
    """
    if (found := _dotted(file.resolve().parent)) is None:
        return None
    root, parts = found
    return root, ".".join(parts if file.stem == "__init__" else (*parts, file.stem))


type _Dotted = tuple[Path, tuple[str, ...]]  # the root directory, and the parts of a dotted name below it


def _dotted(directory: Path) -> _Dotted | None:
    """Return the root and dotted name of a directory in a package: a package itself, or a namespace one below it."""
    parent = directory.parent
    if (directory / "__init__.py").exists():
        # a package continues the name of the package it is in; without one, it is where the name starts
        root, parts = (_dotted(parent) if (parent / "__init__.py").exists() else None) or (parent, ())
        return root, (*parts, directory.name)
    if directory == parent:
        return None  # the root of the file system, and no package on the way
    if (above := _dotted(parent)) is None:
        return None
    root, parts = above
    return root, (*parts, directory.name)


def load_module(file: Path) -> Result[ModuleType, BaseException]:
    """Import the file; the error is whatever the import raised, since importing user code can fail in any way."""
    try:
        return Ok(_import(file))
    except BaseException as e:  # noqa: BLE001
        return Error(e)


def _import(file: Path) -> ModuleType:
    if (package := _package_name(file)) is not None:  # imported by name, so relative imports work
        root, name = package
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        return importlib.import_module(name)
    name = f"_purity_{abs(hash(file.resolve()))}"
    spec = importlib.util.spec_from_file_location(name, file)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {file}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


def _public_functions(module: ModuleType) -> Iterator[tuple[str, FunctionType]]:
    names = getattr(module, "__all__", None)
    return (
        (name, fn)
        for name, fn in inspect.getmembers(module, inspect.isfunction)
        if (name in names if names is not None else not name.startswith("_")) and fn.__module__ == module.__name__
    )


def _function_entry(name: str, fn: FunctionType) -> FunctionInfo:
    impurity = find_impurity(fn)
    entry = FunctionInfo(name=name, line=fn.__code__.co_firstlineno, pure=impurity is None)
    if impurity is not None:
        entry["category"] = impurity.category
        entry["reason"] = impurity.reason
    return entry


def _analyze_file(file: Path) -> ModuleInfo:
    match load_module(file):
        case Error(e):
            return ModuleInfo(path=str(file), file_name=file.name, error=f"{type(e).__name__}: {e}", functions=[])
        case Ok(module):
            functions = [_function_entry(name, fn) for name, fn in _public_functions(module)]
            return ModuleInfo(path=str(file), file_name=file.name, functions=sorted(functions, key=lambda f: f["line"]))


def _exercise_repeated(
    file: Path, name: str, calls: int, timeout: float, runs: int, allow_import_side_effects: bool
) -> ExerciseResult:
    """Exercise a function `runs` times with fresh random inputs; differing statuses make the result flaky."""
    # not-exercisable is decided by the signature, repeating can't change it
    results = list(
        takewhile_inclusive(
            lambda r: r["status"] != "not-exercisable",
            (exercise_sandboxed(file, name, calls, timeout, allow_import_side_effects) for _ in range(runs)),
        )
    )
    statuses = Counter(r["status"] for r in results)
    first_problem = next((r for r in results if r["status"] != "ok"), results[0])
    return cast(
        ExerciseResult, first_problem | {"runs": len(results), "flaky": len(statuses) > 1, "statuses": dict(statuses)}
    )


def analyze(
    path: Path,
    *,
    exercise: bool = False,
    calls: int = 10,
    timeout: float = 10.0,
    jobs: Annotated[int, ge_p(1)] = 4,
    runs: int = 5,
    exclude: tuple[str, ...] | list[str] = DEFAULT_EXCLUDE,
    progress: Callable[[int, int], None] | None = None,
    allow_import_side_effects: bool = False,
) -> list[ModuleInfo]:
    """Report the purity of all public module-level functions found under path. Imports (executes) the modules.

    Files matching an exclude glob are skipped, unless path is that single file. With exercise=True each function is also exercised `runs` times in a sandboxed subprocess, see
    predicate.coverage.sandbox. `progress(done, total)` is called after each exercised function. By default the
    sandbox also guards the import of the module in the subprocess; allow_import_side_effects=True guards only the
    exercised calls.
    """
    files = [path] if path.is_file() else [f for f in sorted(path.rglob("*.py")) if not _excluded(f, exclude)]
    modules = [_analyze_file(file) for file in files]
    if exercise:
        targets = [(Path(m["path"]), f) for m in modules for f in m["functions"]]
        with ThreadPoolExecutor(max_workers=jobs) as executor:
            futures = {
                executor.submit(_exercise_repeated, path, f["name"], calls, timeout, runs, allow_import_side_effects): f
                for path, f in targets
            }
            for done, future in enumerate(as_completed(futures), start=1):
                futures[future]["exercise"] = future.result()
                if progress:
                    progress(done, len(futures))
    return modules


def summarize(modules: Sequence[ModuleInfo]) -> dict[str, int]:
    functions = [f for m in modules for f in m["functions"]]
    pure = sum(f["pure"] for f in functions)
    return {"total": len(functions), "pure": pure, "impure": len(functions) - pure}


def summarize_exercise(modules: Sequence[ModuleInfo]) -> dict[str, int]:
    return dict(Counter(f["exercise"]["status"] for m in modules for f in m["functions"] if "exercise" in f))


def count_flaky(modules: Sequence[ModuleInfo]) -> int:
    return sum(f.get("exercise", {}).get("flaky", False) for m in modules for f in m["functions"])


def failed_only(modules: Sequence[ModuleInfo]) -> list[ModuleInfo]:
    """Keep only the functions whose exercise went wrong, and only the modules that still have any."""
    bad = {
        "failed",
        "mutates-args",
        "blocked",
        "timeout",
        "crashed",
    }  # not-exercisable is a property of the signature, not a failure
    kept = [
        ModuleInfo(**(m | {"functions": [f for f in m["functions"] if f.get("exercise", {}).get("status") in bad]}))
        for m in modules
    ]
    return [m for m in kept if m["functions"]]


def percentage(part: int, total: int) -> float:
    return 100 * part / total if total else 100.0  # nothing to check can't violate a gate


def pure_percentage(modules: Sequence[ModuleInfo]) -> float:
    summary = summarize(modules)
    return percentage(summary["pure"], summary["total"])


def exercisable_percentage(modules: Sequence[ModuleInfo]) -> float:
    """Share of the exercised functions that could be exercised at all (not-exercisable is decided by the signature)."""
    counts = summarize_exercise(modules)
    return percentage(sum(counts.values()) - counts.get("not-exercisable", 0), sum(counts.values()))


def by_package(modules: Sequence[ModuleInfo]) -> dict[str, dict[str, int]]:
    """Pure and total public functions per directory, the ones with the most impure functions first."""
    functions: defaultdict[str, list[FunctionInfo]] = defaultdict(list)
    for m in modules:
        functions[str(Path(m["path"]).parent)].extend(m["functions"])
    counts = {package: {"total": len(fns), "pure": sum(f["pure"] for f in fns)} for package, fns in functions.items()}
    return dict(sorted(counts.items(), key=lambda item: (item[1]["pure"] - item[1]["total"], item[0])))
