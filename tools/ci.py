#!/usr/bin/env python3
"""Run the asset-free continuous-integration boundary for Adventures of Mana."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from verification.support import Context, VerificationError

ROOT = Path(__file__).resolve().parents[1]


def run(
    ctx: Context,
    command: list[str],
    *,
    environment: dict[str, str] | None = None,
    expected_exit: int = 0,
) -> str:
    display = " ".join(command)
    print(f"+ {display}", flush=True)
    result = ctx.run(command, environment=environment)
    ctx.require(
        result.returncode == expected_exit,
        (f"command returned {result.returncode}, expected {expected_exit}: {display}"),
    )
    return result.stdout or ""


def resolve_build_directory(value: str) -> Path:
    path = (ROOT / value).resolve()
    build_root = (ROOT / "build").resolve()
    if path == build_root or build_root not in path.parents:
        raise ValueError(f"CI build directory must be a child of {build_root}: {path}")
    return path


def configure(ctx: Context, build_directory: Path) -> None:
    environment = os.environ.copy()
    environment.setdefault("CC", "clang")
    environment.setdefault("CXX", "clang++")
    run(
        ctx,
        [
            "cmake",
            "-S",
            str(ROOT),
            "-B",
            str(build_directory),
            "-G",
            "Ninja",
            "-DCMAKE_BUILD_TYPE=Release",
        ],
        environment=environment,
    )


def verify_source_boundary(ctx: Context) -> None:
    history = run(ctx, ["git", "rev-parse", "--is-shallow-repository"])
    ctx.require(history.strip() == "false", "CI requires a complete Git history")
    python = sys.executable
    run(ctx, [python, "tools/check_source_policy.py", "--selftest"])
    run(ctx, [python, "tools/check_source_policy.py"])
    run(ctx, [python, "tools/check_structure.py", "--selftest"])
    run(ctx, [python, "tools/check_structure.py"])


def build_product(ctx: Context, build_directory: Path) -> None:
    run(
        ctx,
        [
            "cmake",
            "--build",
            str(build_directory),
            "--target",
            "mana",
            "mana_render_normals_selftest",
            "--parallel",
            "2",
        ],
    )


def verify_asset_free_boundary(ctx: Context, build_directory: Path) -> None:
    selftest = build_directory / "mana_render_normals_selftest"
    game = build_directory / "mana"
    run(ctx, [str(selftest)])

    help_output = run(ctx, [str(game), "--help"])
    ctx.require(
        "With no options, plays from the default start room." in help_output,
        "the built product help omitted the default game target",
    )

    missing_archive = build_directory / "ci-missing-game-archive.mpk"
    if missing_archive.exists():
        raise VerificationError(
            f"negative-control path unexpectedly exists: {missing_archive}"
        )
    missing_output = run(
        ctx,
        [str(game), "--archive", str(missing_archive), "--no-audio"],
        expected_exit=1,
    )
    ctx.require(
        "cannot open archive" in missing_output,
        "missing-game-archive negative failed without naming the rejected archive",
    )

    print(
        "CI boundary passed: built 1 shipping executable, ran 1 native self-test, "
        "exercised 1 help path, and rejected 1 missing game archive."
    )


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--build-dir",
        default="build/ci/linux-x86-64",
        help="project-local build directory below build/",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    ctx = Context()
    try:
        build_directory = resolve_build_directory(arguments.build_dir)
        verify_source_boundary(ctx)
        configure(ctx, build_directory)
        build_product(ctx, build_directory)
        verify_asset_free_boundary(ctx, build_directory)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"CI FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
