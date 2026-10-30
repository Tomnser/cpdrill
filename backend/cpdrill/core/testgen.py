"""Hidden-test generation and its committed manifest.

Generated inputs use seeds 1, 2, 3, … in the order of `tests.generate`, so the hidden set is
reproducible. Hand-written hidden inputs (any name not starting with `gen-`) are kept; their
outputs are recomputed from the reference solution like the generated ones.

`tests/manifest.json` records a hash of everything the hidden tests are derived from
(`inputs`) and a hash of every resulting hidden file. Generated files are gitignored; the
manifest is committed, so a fresh checkout can rebuild them and prove they are identical.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from cpdrill.core.exercise import TESTS_DIR, Exercise, Role, harness_filename
from cpdrill.core.judge import build_program, execute, time_limit_ms
from cpdrill.core.languages.base import BuildProfile, Language
from cpdrill.core.loader import GENERATOR_FOR_TESTS
from cpdrill.core.schema import Kind
from cpdrill.core.stress import StressError, generate_input
from cpdrill.core.tests_io import GENERATED_PREFIX, TestGroup, group_dir, input_files

MANIFEST = "manifest.json"
HASH_SCHEME = b"1"
"""Bump when the composition of the inputs hash changes."""


class TestGenError(Exception):
    __test__ = False


@dataclass(frozen=True)
class Manifest:
    inputs: str
    files: dict[str, str]

    def to_json(self) -> str:
        return json.dumps({"inputs": self.inputs, "files": self.files}, indent=2, sort_keys=True)


class BuildStatus(StrEnum):
    UP_TO_DATE = "up to date"
    RESTORED = "restored"
    """Inputs unchanged; missing or modified files were regenerated and match the manifest."""
    REBUILT = "rebuilt"
    """Inputs changed (or no manifest yet); files regenerated and the manifest rewritten."""


@dataclass(frozen=True)
class BuildTestsReport:
    status: BuildStatus
    files: int


@dataclass(frozen=True)
class Drift:
    """How the regenerated hidden tests compare with the manifest and with the files on disk."""

    inputs_hash: str
    regenerated: dict[str, str]
    manifest: Manifest | None

    @property
    def inputs_changed(self) -> bool:
        return self.manifest is None or self.manifest.inputs != self.inputs_hash

    @property
    def changed_files(self) -> list[str]:
        recorded = self.manifest.files if self.manifest is not None else {}
        return sorted(differences(recorded, self.regenerated))


# --- manifest ----------------------------------------------------------------------------------


def manifest_path(exercise: Exercise) -> Path:
    return exercise.root / TESTS_DIR / MANIFEST


def read_manifest(exercise: Exercise) -> Manifest | None:
    path = manifest_path(exercise)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return Manifest(
            inputs=str(data["inputs"]), files={k: str(v) for k, v in data["files"].items()}
        )
    except (ValueError, KeyError, AttributeError) as exc:
        raise TestGenError(f"{TESTS_DIR}/{MANIFEST} is malformed: {exc}") from exc


def write_manifest(exercise: Exercise, manifest: Manifest) -> None:
    manifest_path(exercise).write_text(manifest.to_json() + "\n", encoding="utf-8")


def inputs_hash(exercise: Exercise, reference: Language) -> str:
    """Hash of everything hidden tests are derived from: generator, seeds, solution, inputs."""
    digest = hashlib.sha256()

    def part(label: str, data: bytes) -> None:
        digest.update(label.encode() + b"\0" + len(data).to_bytes(8, "big") + data)

    spec = exercise.spec
    part("scheme", HASH_SCHEME)
    generate = [g.model_dump() for g in spec.tests.generate]
    part("generate", json.dumps(generate, sort_keys=True).encode())
    if spec.tests.generate:
        part(GENERATOR_FOR_TESTS, exercise.path(GENERATOR_FOR_TESTS).read_bytes())
    part("solution", exercise.source(Role.SOLUTION, reference.source_ext).read_bytes())
    if spec.kind is Kind.FUNCTION:
        part("harness", exercise.path(harness_filename(reference.source_ext)).read_bytes())
    for path in _hand_written_inputs(exercise):
        part(f"input:{path.name}", path.read_bytes())
    return digest.hexdigest()


def hash_files(directory: Path) -> dict[str, str]:
    if not directory.is_dir():
        return {}
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
        if path.suffix in {".in", ".out"}
    }


# --- generation --------------------------------------------------------------------------------


def regenerate(exercise: Exercise, reference: Language, target: Path) -> None:
    """Write the complete hidden set (inputs and outputs) into the empty directory `target`."""
    for path in _hand_written_inputs(exercise):
        shutil.copyfile(path, target / path.name)
    seed = 0
    for spec in exercise.spec.tests.generate:
        for _ in range(spec.count):
            seed += 1
            try:
                data = generate_input(exercise, GENERATOR_FOR_TESTS, seed, spec.args)
            except StressError as exc:
                raise TestGenError(str(exc)) from exc
            (target / f"{GENERATED_PREFIX}{seed:02d}.in").write_bytes(data)

    solution = exercise.source(Role.SOLUTION, reference.source_ext).read_text(encoding="utf-8")
    build = build_program(exercise, reference, solution, BuildProfile.RELEASE)
    if not build.ok:
        raise TestGenError(f"reference solution does not compile:\n{build.log}")
    time_ms = time_limit_ms(exercise, 1)
    with tempfile.TemporaryDirectory(prefix="cpdrill-buildtests-") as cwd:
        for in_path in input_files(target):
            result = execute(build, in_path.read_bytes(), time_ms=time_ms, cwd=Path(cwd))
            if not result.ok or result.cpu_ms > time_ms:
                reason = result.signal_name or f"exit {result.exit_code}, {result.cpu_ms} ms"
                raise TestGenError(f"reference solution failed on hidden/{in_path.name}: {reason}")
            in_path.with_suffix(".out").write_bytes(result.stdout)


def compute_drift(exercise: Exercise, reference: Language, target: Path) -> Drift:
    """Regenerate into `target` and compare the result with the manifest."""
    regenerate(exercise, reference, target)
    return Drift(inputs_hash(exercise, reference), hash_files(target), read_manifest(exercise))


def install(exercise: Exercise, source: Path, drift: Drift) -> None:
    """Replace the derived hidden files with `source` and record them in the manifest."""
    hidden = group_dir(exercise, TestGroup.HIDDEN)
    hidden.mkdir(parents=True, exist_ok=True)
    for path in hidden.iterdir():
        if path.name.startswith(GENERATED_PREFIX) or path.suffix == ".out":
            path.unlink()
    for path in source.iterdir():
        shutil.copyfile(path, hidden / path.name)
    write_manifest(exercise, Manifest(drift.inputs_hash, drift.regenerated))


def build_tests(
    exercise: Exercise, reference: Language, *, force: bool = False
) -> BuildTestsReport:
    """`cpdrill build-tests` for one exercise.

    Skips the work when the inputs hash matches the manifest and the files on disk match it.
    When only files are missing (a fresh checkout), the regenerated set must equal the manifest.
    """
    manifest = read_manifest(exercise)
    current = inputs_hash(exercise, reference)
    on_disk = hash_files(group_dir(exercise, TestGroup.HIDDEN))
    if (
        not force
        and manifest is not None
        and manifest.inputs == current
        and on_disk == manifest.files
    ):
        return BuildTestsReport(BuildStatus.UP_TO_DATE, len(on_disk))

    with tempfile.TemporaryDirectory(prefix="cpdrill-hidden-") as tmp:
        drift = compute_drift(exercise, reference, Path(tmp))
        if not drift.inputs_changed and drift.changed_files:
            raise TestGenError(
                "regenerated tests differ from the manifest although their inputs did not change "
                f"({describe_files(drift.changed_files)}). gen.py or the solution is not "
                "deterministic, or the platform changed. Inspect, then run "
                "`cpdrill validate --accept`."
            )
        install(exercise, Path(tmp), drift)
    status = BuildStatus.REBUILT if drift.inputs_changed else BuildStatus.RESTORED
    return BuildTestsReport(status, len(drift.regenerated))


def describe_files(names: list[str], shown: int = 4) -> str:
    more = f" and {len(names) - shown} more" if len(names) > shown else ""
    return ", ".join(names[:shown]) + more


def _hand_written_inputs(exercise: Exercise) -> list[Path]:
    hidden = group_dir(exercise, TestGroup.HIDDEN)
    return [p for p in input_files(hidden) if not p.name.startswith(GENERATED_PREFIX)]


def differences(expected: dict[str, str], actual: dict[str, str]) -> set[str]:
    return {
        name for name in expected.keys() | actual.keys() if expected.get(name) != actual.get(name)
    }
