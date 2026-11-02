"""Authoring commands: `cpdrill new | build-tests | validate`.

Exercise arguments are either a filesystem path or `<track>/<id>` relative to the exercises root,
so the commands work from any directory.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, NoReturn

import typer

from cpdrill.core.config import Config, load_config
from cpdrill.core.languages.base import BuildProfile, Language
from cpdrill.core.languages.registry import REFERENCE_LANGUAGE, build_languages
from cpdrill.core.loader import discover
from cpdrill.core.scaffold import ScaffoldError, create_exercise
from cpdrill.core.schema import Kind
from cpdrill.core.testgen import TestGenError, build_tests
from cpdrill.core.validate import validate_tree

app = typer.Typer(no_args_is_help=True, add_completion=False, help=__doc__)


@app.command()
def new(
    target: Annotated[str, typer.Argument(help="<track>/<id>, e.g. algorithms/segment-tree-sum")],
    kind: Annotated[Kind, typer.Option(help="stdio program or function + harness")] = Kind.STDIO,
) -> None:
    """Scaffold a new exercise folder with every file and example content."""
    config = load_config()
    track, sep, exercise_id = target.partition("/")
    if not sep:
        _fail("target must look like <track>/<id>")
    try:
        path = create_exercise(config.exercises_dir, track, exercise_id, kind)
    except ScaffoldError as exc:
        _fail(str(exc))
    typer.echo(f"created {path}")
    typer.echo("next: edit the files, then `cpdrill build-tests` and `cpdrill validate`")


@app.command("build-tests")
def build_tests_command(
    target: Annotated[
        str | None, typer.Argument(help="exercise, track folder or root (default: all)")
    ] = None,
    force: Annotated[
        bool, typer.Option("--force", help="regenerate even when the manifest says up to date")
    ] = False,
) -> None:
    """Regenerate hidden tests and tests/manifest.json; skip exercises whose inputs are unchanged.

    Hidden inputs come from gen.py with fixed seeds, outputs from solution.cpp.
    """
    config = load_config()
    registry = discover(_resolve(config, target) if target else config.exercises_dir)
    reference = _reference(config)
    failed = len(registry.errors)
    for error in registry.errors:
        typer.echo(typer.style(f"skipped {error.path}: {error.message}", fg="red"))
    for exercise in registry.all():
        try:
            report = build_tests(exercise, reference, force=force)
        except TestGenError as exc:
            typer.echo(typer.style(f"FAIL {exercise.id}: {exc}", fg="red"))
            failed += 1
            continue
        typer.echo(f"ok   {exercise.id}: {report.status.value} ({report.files} files)")
    if failed:
        raise typer.Exit(1)


@app.command()
def validate(
    target: Annotated[
        str | None, typer.Argument(help="exercise, track folder or root (default: all)")
    ] = None,
    jobs: Annotated[int, typer.Option(min=1, help="exercises checked in parallel")] = (
        os.cpu_count() or 2
    ),
    accept: Annotated[
        bool,
        typer.Option(
            "--accept", help="record regenerated hidden tests that differ from the manifest"
        ),
    ] = False,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose", "-v", help="also show which hidden test rejects each wrong/ solution"
        ),
    ] = False,
) -> None:
    """Check schema, files, reproducible hidden tests, reference AC, brute agreement, starter,
    and that the hidden tests reject every known-wrong solution."""
    config = load_config()
    reference = _reference(config)
    root = _resolve(config, target) if target else config.exercises_dir
    reports = validate_tree(root, reference, jobs=jobs, accept=accept)
    failed = 0
    for report in reports:
        label = report.exercise_id or str(report.path)
        mark = typer.style("ok  ", fg="green") if report.ok else typer.style("FAIL", fg="red")
        typer.echo(f"{mark} {label}")
        for issue in report.issues:
            if issue.level == "info" and not verbose:
                continue
            color = {"error": "red", "warning": "yellow", "info": "cyan"}[issue.level]
            typer.echo(typer.style(f"     {issue.level}: ", fg=color) + issue.message)
        failed += not report.ok
    typer.echo(f"{len(reports) - failed}/{len(reports)} exercises valid")
    if failed:
        raise typer.Exit(1)


def _reference(config: Config) -> Language:
    language = build_languages(config)[REFERENCE_LANGUAGE]
    status = language.status()
    for profile in BuildProfile:
        info = status.profiles[profile]
        compiler = info.compiler or "unavailable"
        typer.echo(f"{language.display_name} {profile.value}: {compiler} {info.note}".rstrip())
    for warning in status.warnings:
        typer.echo(typer.style(f"warning: {warning}", fg="yellow"))
    if not status.available:
        _fail(f"no working {language.display_name} compiler")
    return language


def _resolve(config: Config, target: str) -> Path:
    path = Path(target)
    if path.exists():
        return path.resolve()
    under_root = config.exercises_dir / target
    if under_root.exists():
        return under_root
    _fail(f"{target} is neither a path nor <track>/<id> under {config.exercises_dir}")


def _fail(message: str) -> NoReturn:
    typer.echo(typer.style(f"error: {message}", fg="red"), err=True)
    raise typer.Exit(2)
