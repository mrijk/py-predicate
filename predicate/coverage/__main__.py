import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Any

import typer

from predicate import ge_p
from predicate.coverage.purity import (
    DEFAULT_EXCLUDE,
    FunctionInfo,
    ModuleInfo,
    analyze,
    by_package,
    count_flaky,
    exercisable_percentage,
    failed_only,
    pure_percentage,
    summarize,
    summarize_exercise,
)

app = typer.Typer(add_completion=False)

WARNING = (
    "Exercising functions in sandboxed subprocesses: file writes and deletes, spawning processes and network "
    "access are blocked. This is a best-effort guard against accidents, not a security boundary."
)


@app.command()
def purity(
    path: Annotated[Path, typer.Argument(exists=True, help="Python file or directory to analyze")],
    snapshot: Annotated[
        Path | None, typer.Option("--snapshot", "-o", help="Write a JSON snapshot of every function scanned")
    ] = None,
    exercise: Annotated[bool, typer.Option("--exercise", help="Also exercise each function in a sandbox")] = False,
    calls: Annotated[int, typer.Option("--calls", "-n", help="Generated calls per function")] = 10,
    timeout: Annotated[float, typer.Option(help="Seconds before an exercised function is killed")] = 10.0,
    jobs: Annotated[int, typer.Option("--jobs", "-j", min=1, help="Functions exercised in parallel"), ge_p(1)] = 4,
    failed: Annotated[
        bool, typer.Option("--failed", help="With --exercise: only list/snapshot failed exercises")
    ] = False,
    runs: Annotated[int, typer.Option(help="Times each function is exercised; differing results are flaky")] = 5,
    as_json: Annotated[bool, typer.Option("--json", help="Print the report as JSON instead of text")] = False,
    exclude: Annotated[
        list[str] | None,
        typer.Option(
            "--exclude", help=f"Glob of files to skip, repeatable. Always skipped: {', '.join(DEFAULT_EXCLUDE)}"
        ),
    ] = None,
    allow_import_side_effects: Annotated[
        bool,
        typer.Option(
            "--allow-import-side-effects",
            help="With --exercise: guard only the calls, not the import (for modules that spawn, write or bind on import)",
        ),
    ] = False,
    min_pure: Annotated[
        float | None, typer.Option(min=0, max=100, help="Exit with 1 when less than this percentage is pure")
    ] = None,
    min_exercisable: Annotated[
        float | None,
        typer.Option(
            min=0, max=100, help="With --exercise: exit with 1 when less than this percentage can be exercised"
        ),
    ] = None,
) -> None:
    """Report pure and impure public functions. Note: this imports (executes) the analyzed modules."""
    if (failed or min_exercisable is not None or allow_import_side_effects) and not exercise:
        raise typer.BadParameter("--failed, --min-exercisable and --allow-import-side-effects need --exercise")
    if exercise:
        typer.echo(WARNING, err=True)
    patterns = [*DEFAULT_EXCLUDE, *(exclude or [])]
    progress = _progress if exercise and _stderr_is_tty() else None  # keep piped and CI output clean
    modules = analyze(
        path,
        exercise=exercise,
        calls=calls,
        timeout=timeout,
        jobs=jobs,
        runs=runs,
        exclude=patterns,
        progress=progress,
        allow_import_side_effects=allow_import_side_effects,
    )
    shown = failed_only(modules) if failed else modules
    _output(modules, shown, exercise, as_json, snapshot)
    _exit_on_failed_gates(_gate_failures(modules, min_pure, min_exercisable))


def _stderr_is_tty() -> bool:
    return sys.stderr.isatty()


def _progress(done: int, total: int) -> None:
    typer.echo(f"\rexercised {done}/{total}", nl=done == total, err=True)


def _output(
    modules: Sequence[ModuleInfo], shown: Sequence[ModuleInfo], exercise: bool, as_json: bool, snapshot: Path | None
) -> None:
    if snapshot is not None:
        snapshot.write_text(json.dumps(shown, indent=2) + "\n")
    if as_json:
        typer.echo(json.dumps({"summary": _summary(modules, exercise), "modules": shown}, indent=2))
    else:
        _report(modules, shown, exercise)


def _exit_on_failed_gates(failures: Sequence[str]) -> None:
    for failure in failures:
        typer.echo(failure, err=True)
    if failures:
        raise typer.Exit(1)


def _summary(modules: Sequence[ModuleInfo], exercise: bool) -> dict[str, Any]:
    summary = summarize(modules)
    result: dict[str, Any] = summary | {"pure_percentage": pure_percentage(modules)}
    if exercise:
        result |= {
            "exercise": summarize_exercise(modules),
            "flaky": count_flaky(modules),
            "exercisable_percentage": exercisable_percentage(modules),
        }
    return result


def _gate_failures(modules: Sequence[ModuleInfo], min_pure: float | None, min_exercisable: float | None) -> list[str]:
    pure = pure_percentage(modules)
    exercisable = exercisable_percentage(modules)
    return [
        message
        for message, failed in [
            (f"FAIL: {pure:.1f}% pure, below --min-pure {min_pure}", min_pure is not None and pure < min_pure),
            (
                f"FAIL: {exercisable:.1f}% exercisable, below --min-exercisable {min_exercisable}",
                min_exercisable is not None and exercisable < min_exercisable,
            ),
        ]
        if failed
    ]


def _report(modules: Sequence[ModuleInfo], shown: Sequence[ModuleInfo], exercise: bool) -> None:
    summary = summarize(modules)
    pure = pure_percentage(modules)
    typer.echo(f"{summary['pure']}/{summary['total']} public functions pure ({pure:.0f}%), {summary['impure']} impure")
    if exercise:
        typer.echo(f"exercise: {summarize_exercise(modules)}, {count_flaky(modules)} flaky")
    typer.echo("by package:")
    for package, counts in by_package(modules).items():
        typer.echo(f"  {package}: {counts['pure']}/{counts['total']} pure")
    for module in shown:
        if "error" in module:
            typer.echo(f"{module['path']}: ERROR {module['error']}")
        for fn in module["functions"]:
            typer.echo(f"{module['path']}:{fn['line']} {fn['name']}: {_verdict(fn)}")


def _verdict(fn: FunctionInfo) -> str:
    result = "pure" if fn["pure"] else "IMPURE"
    outcome = fn.get("exercise")
    if outcome is None:
        return result
    return f"{result}, exercise: {outcome['status']}{' (FLAKY)' if outcome['flaky'] else ''}"


if __name__ == "__main__":
    app()
