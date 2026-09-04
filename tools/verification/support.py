"""Shared process, assertion, and filesystem boundaries for verification."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class VerificationError(RuntimeError):
    """An early verifier precondition or mandatory phase failed."""


@dataclass
class Context:
    root: Path = ROOT
    failures: list[str] = field(default_factory=list)
    environment: dict[str, str] = field(default_factory=lambda: os.environ.copy())

    def __post_init__(self) -> None:
        self.environment.setdefault("SDL_VIDEODRIVER", "offscreen")
        self.environment.setdefault("SDL_AUDIODRIVER", "dummy")

    def path(self, relative: str) -> Path:
        return self.root / relative

    def section(self, title: str) -> None:
        print(f"=== {title} ===", flush=True)

    def run(
        self,
        command: Sequence[str],
        *,
        cwd: Path | None = None,
        environment: Mapping[str, str] | None = None,
        log: Path | None = None,
        show: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        merged_environment = self.environment.copy()
        if environment:
            merged_environment.update(environment)
        result = subprocess.run(
            [str(part) for part in command],
            cwd=cwd or self.root,
            env=merged_environment,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        output = result.stdout or ""
        if log is not None:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(output, encoding="utf-8")
        if show and output:
            print(output, end="" if output.endswith("\n") else "\n")
        return result

    def require(self, condition: bool, message: str) -> None:
        if not condition:
            raise VerificationError(message)

    def check(self, condition: bool, message: str) -> None:
        if not condition:
            self.failures.append(message)
            print(f"VERIFY CHECK FAILED: {message}")

    def must_run(self, command: Sequence[str], **kwargs: object) -> str:
        result = self.run(command, **kwargs)
        self.require(
            result.returncode == 0,
            f"command returned {result.returncode}: {' '.join(map(str, command))}",
        )
        return result.stdout or ""

    def check_run(
        self,
        command: Sequence[str],
        *,
        label: str,
        literals: Sequence[str] = (),
        regexes: Sequence[str] = (),
        counts: Mapping[str, int] | None = None,
        absent: Sequence[str] = (),
        expect_success: bool = True,
        log: Path | None = None,
        cwd: Path | None = None,
        show: bool = False,
    ) -> str:
        result = self.run(command, cwd=cwd, log=log, show=show)
        expected_code = (
            result.returncode == 0 if expect_success else result.returncode != 0
        )
        self.check(expected_code, f"{label}: unexpected exit {result.returncode}")
        output = result.stdout or ""
        for literal in literals:
            self.check(literal in output, f"{label}: missing output {literal!r}")
        for pattern in regexes:
            self.check(
                re.search(pattern, output, re.MULTILINE) is not None,
                f"{label}: output did not match /{pattern}/",
            )
        for literal, expected in (counts or {}).items():
            actual = output.count(literal)
            self.check(
                actual == expected,
                f"{label}: {literal!r} occurred {actual} times, expected {expected}",
            )
        for literal in absent:
            self.check(literal not in output, f"{label}: forbidden output {literal!r}")
        return output

    def same_file(self, first: Path, second: Path, label: str) -> None:
        try:
            same = first.read_bytes() == second.read_bytes()
        except OSError as error:
            self.check(False, f"{label}: {error}")
            return
        self.check(same, f"{label}: files differ: {first} and {second}")

    def nonempty_file(self, path: Path, label: str) -> None:
        try:
            size = path.stat().st_size
        except OSError as error:
            self.check(False, f"{label}: {error}")
            return
        self.check(size > 0, f"{label}: {path} is empty")


def runtime_preflight(
    game: Path, asset_directory: Path, source_binary: Path
) -> tuple[bool, str]:
    if not game.is_file() or not os.access(game, os.X_OK):
        return (
            False,
            f"game binary {game} is missing or not executable; 0 gameplay checks ran",
        )
    if not asset_directory.is_dir():
        return (
            False,
            f"runtime asset directory {asset_directory} is missing; 0 gameplay checks ran",
        )
    if not source_binary.is_file():
        return (
            False,
            f"source binary {source_binary} is missing; 0 static extraction checks ran",
        )
    return True, "runtime preflight passed"


def selftest() -> int:
    fixture = Context(root=ROOT)
    fixture.check_run(
        [sys.executable, "-c", "print('positive', end='')"],
        label="positive fixture",
        literals=("positive",),
    )
    fixture.check_run(
        [sys.executable, "-c", "print('negative', end=''); raise SystemExit(3)"],
        label="negative fixture",
        literals=("negative",),
        expect_success=False,
    )
    valid, message = runtime_preflight(
        ROOT / "tools/verify.py", ROOT / "tools", ROOT / "README.md"
    )
    fixture.check(
        valid and message == "runtime preflight passed", "valid preflight failed"
    )
    missing, message = runtime_preflight(
        ROOT / "tools/DOES_NOT_EXIST", ROOT / "tools", ROOT / "README.md"
    )
    fixture.check(
        not missing and "0 gameplay checks ran" in message,
        "missing executable preflight did not fail with a denominator",
    )
    if fixture.failures:
        print("verification support selftest failed")
        return 1
    print("verification support selftest: positive and negative commands distinguished")
    return 0
