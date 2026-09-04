#!/usr/bin/env python3
"""Ratchet project structure, tooling, configuration, and diagnostics debt."""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SUFFIXES = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp"}
IGNORED_DIRECTORIES = {".git", ".venv", "build", "scratch"}

# These predate the Python-only policy. Each entry is debt, not precedent: a
# replacement removes it from this set; no new shell entry may be added.
SHELL_DEBT = {
    "tools/bootstrap_shadercross_linux.sh",
    "tools/clean_verify_outputs.sh",
    "tools/compile_shaders.sh",
}
SHELL_SUFFIXES = {
    ".sh",
    ".bash",
    ".zsh",
    ".fish",
    ".csh",
    ".ksh",
    ".ps1",
    ".bat",
    ".cmd",
}
SHELL_SHEBANG = re.compile(rb"^#![^\n]*(?:/|\b)(?:ba|z|k|da|fi|c|tc)?sh(?:\s|$)")


@dataclass(frozen=True)
class PatternDebt:
    label: str
    pattern: re.Pattern[str]
    allowed: dict[str, int]


PATTERN_DEBTS = (
    PatternDebt(
        "direct standard-error diagnostic",
        re.compile(r"\bstderr\b|std::cerr"),
        {"src/host/main.cpp": 1},
    ),
    PatternDebt(
        "direct environment lookup",
        re.compile(r"(?<![A-Za-z0-9_])(?:std::)?getenv\s*\(|SDL_getenv\s*\("),
        {"src/host/main.cpp": 3},
    ),
)

LINE_DEBT = {"src/host/main.cpp": 6819}


def iter_project_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRECTORIES for part in path.relative_to(root).parts):
            continue
        yield path


def shell_violations(paths: Iterable[str]) -> list[str]:
    shell_paths = {path for path in paths if path != "run.sh"}
    failures = [
        f"non-launcher shell tool is not allowed: {path}"
        for path in sorted(shell_paths - SHELL_DEBT)
    ]
    failures.extend(
        f"stale shell debt allowlist entry must be removed: {path}"
        for path in sorted(SHELL_DEBT - shell_paths)
    )
    return failures


def pattern_violations(
    sources: dict[str, str], debts: Iterable[PatternDebt] = PATTERN_DEBTS
) -> list[str]:
    failures: list[str] = []
    for debt in debts:
        measured = {
            path: len(debt.pattern.findall(text))
            for path, text in sources.items()
            if debt.pattern.search(text)
        }
        for path in sorted(set(measured) | set(debt.allowed)):
            count = measured.get(path, 0)
            limit = debt.allowed.get(path, 0)
            if count > limit:
                failures.append(
                    f"{debt.label}: {path} has {count}, allowed existing debt is {limit}"
                )
            elif count < limit:
                failures.append(
                    f"{debt.label}: {path} fell to {count}; lower the stale debt limit {limit}"
                )
    return failures


def line_violations(
    sources: dict[str, str], limits: dict[str, int] = LINE_DEBT
) -> list[str]:
    failures: list[str] = []
    for path, limit in limits.items():
        text = sources.get(path)
        if text is None:
            failures.append(f"line-count ratchet target is missing: {path}")
            continue
        measured = len(text.splitlines())
        if measured > limit:
            failures.append(
                f"monolith growth: {path} has {measured} lines, existing debt limit is {limit}"
            )
        elif measured < limit:
            failures.append(
                f"monolith shrink: {path} has {measured} lines; lower the stale debt limit {limit}"
            )
    return failures


def is_shell_description(name: str, first_line: bytes) -> bool:
    if Path(name).suffix.lower() in SHELL_SUFFIXES:
        return True
    return SHELL_SHEBANG.search(first_line) is not None


def is_shell_tool(path: Path) -> bool:
    with path.open("rb") as stream:
        return is_shell_description(path.name, stream.readline(256))


def scan(root: Path) -> tuple[int, list[str], dict[str, str]]:
    paths = list(iter_project_files(root))
    shell_paths = [str(path.relative_to(root)) for path in paths if is_shell_tool(path)]
    sources = {
        str(path.relative_to(root)): path.read_text(encoding="utf-8")
        for path in paths
        if path.suffix in SOURCE_SUFFIXES
    }
    if not sources:
        raise RuntimeError(f"scanned 0 C/C++ source files under {root}")
    return len(paths), shell_paths, sources


def violations(root: Path) -> tuple[int, list[str]]:
    scanned, shell_paths, sources = scan(root)
    failures = shell_violations(shell_paths)
    failures.extend(pattern_violations(sources))
    failures.extend(line_violations(sources))
    return scanned, failures


def selftest() -> int:
    shell_scan_positive = is_shell_description("run.sh", b"#!/bin/sh\n")
    shell_scan_shebang = is_shell_description("new_gate", b"#!/usr/bin/env bash\n")
    shell_scan_negative = is_shell_description("verify.py", b"#!/usr/bin/env python3\n")
    shell_positive = shell_violations(["run.sh", *SHELL_DEBT])
    shell_negative = shell_violations(["tools/new_gate.sh"])
    shell_stale = shell_violations(["run.sh", *sorted(SHELL_DEBT)[1:]])
    fixture_debt = PatternDebt(
        "fixture diagnostic",
        re.compile(r"stderr"),
        {"src/legacy.cpp": 1},
    )
    pattern_positive = pattern_violations(
        {"src/legacy.cpp": "stderr", "src/clean.cpp": "logger"},
        (fixture_debt,),
    )
    pattern_growth = pattern_violations(
        {"src/legacy.cpp": "stderr stderr"}, (fixture_debt,)
    )
    pattern_stale = pattern_violations({"src/legacy.cpp": ""}, (fixture_debt,))
    new_pattern = PatternDebt("fixture diagnostic", re.compile(r"stderr"), {})
    pattern_new = pattern_violations({"src/new.cpp": "stderr"}, (new_pattern,))
    line_positive = line_violations(
        {"src/host/main.cpp": "one\ntwo\n"}, {"src/host/main.cpp": 2}
    )
    line_growth = line_violations(
        {"src/host/main.cpp": "one\ntwo\nthree\n"}, {"src/host/main.cpp": 2}
    )
    if (
        not shell_scan_positive
        or not shell_scan_shebang
        or shell_scan_negative
        or shell_positive
        or len(shell_negative) != 4
        or len(shell_stale) != 1
        or pattern_positive
        or len(pattern_growth) != 1
        or len(pattern_stale) != 1
        or len(pattern_new) != 1
        or line_positive
        or len(line_growth) != 1
    ):
        print("SOURCE POLICY SELFTEST FAIL: positive/negative discrimination failed")
        return 1
    print(
        "source policy selftest: accepted existing debt; rejected 1 shell tool, "
        "1 debt increase, 1 new direct diagnostic, and monolith growth"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    arguments = parser.parse_args()
    if arguments.selftest:
        return selftest()

    try:
        scanned, failures = violations(ROOT)
    except (OSError, RuntimeError, UnicodeError) as error:
        print(f"SOURCE POLICY FAIL: {error}")
        return 2
    print(f"source policy: scanned {scanned} files; {len(failures)} violation(s)")
    for failure in failures:
        print(f"SOURCE POLICY FAIL: {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
