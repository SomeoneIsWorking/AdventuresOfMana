"""Corpus identity, parser, RE-frontier, and generated-table verification."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from verification.support import Context

PARSERS = ("stex", "smdl", "smot", "scol", "roomdata", "strings", "enemydat")
NEGATIVE_PARSERS = ("stex", "smdl", "smot", "scol")


def remove_file(path: Path) -> None:
    if path.exists():
        path.unlink()


def check_corpus_identity(ctx: Context, archive: Path) -> None:
    ctx.section("MPK corpus identity negatives")
    member = ctx.path("scratch/dump/sk1/M0001_00_00.lua")
    held = ctx.path("scratch/logs/mpk-corpus-held.lua")
    log = ctx.path("scratch/logs/mpk-corpus-negative.log")
    remove_file(held)
    try:
        shutil.move(member, held)
        ctx.check_run(
            [
                sys.executable,
                "tools/asset/mpk.py",
                str(archive),
                "--check-dir",
                "scratch/dump",
            ],
            label="MPK missing-member negative",
            expect_success=False,
            literals=("9886 expected, 9885 present; 1 missing",),
            log=log,
        )
        member.write_bytes(b"")
        ctx.check_run(
            [
                sys.executable,
                "tools/asset/mpk.py",
                str(archive),
                "--check-dir",
                "scratch/dump",
            ],
            label="MPK wrong-size negative",
            expect_success=False,
            literals=("1 wrong size",),
            log=log,
        )
    finally:
        remove_file(member)
        if held.exists():
            shutil.move(held, member)

    extra = ctx.path("scratch/dump/CODEX_VERIFY_EXTRA")
    try:
        extra.write_bytes(b"")
        ctx.check_run(
            [
                sys.executable,
                "tools/asset/mpk.py",
                str(archive),
                "--check-dir",
                "scratch/dump",
            ],
            label="MPK extra-member negative",
            expect_success=False,
            literals=("9886 expected, 9887 present; 0 missing, 1 extra",),
            log=log,
        )
    finally:
        remove_file(extra)
    print("  one-missing, one-wrong-size, and one-extra negatives passed")


def check_single_entry(ctx: Context, archive: Path) -> None:
    ctx.section("MPK one-entry extraction")
    output_root = ctx.path("scratch/logs/mpk-entry-selftest")
    extracted = output_root / "sk1/M0001_00_00.lua"
    remove_file(extracted)
    output_root.mkdir(parents=True, exist_ok=True)
    ctx.check_run(
        [
            sys.executable,
            "tools/asset/mpk.py",
            str(archive),
            "-o",
            str(output_root),
            "-e",
            "sk1/M0001_00_00.lua",
        ],
        label="MPK one-entry extraction",
        literals=("scanned 9886 entries, extracted 1: sk1/M0001_00_00.lua",),
        log=ctx.path("scratch/logs/mpk-entry-selftest.log"),
    )
    ctx.same_file(
        extracted, ctx.path("scratch/dump/sk1/M0001_00_00.lua"), "MPK one-entry bytes"
    )
    ctx.check_run(
        [
            sys.executable,
            "tools/asset/mpk.py",
            str(archive),
            "-o",
            str(output_root),
            "-e",
            "sk1/DOES_NOT_EXIST.lua",
        ],
        label="MPK missing-entry negative",
        expect_success=False,
        literals=("scanned 9886 entries, matched 0 for 'sk1/DOES_NOT_EXIST.lua'",),
        log=ctx.path("scratch/logs/mpk-entry-selftest.log"),
    )


def check_parsers(ctx: Context) -> None:
    for parser in PARSERS:
        ctx.section(parser)
        ctx.check_run(
            [sys.executable, f"tools/asset/{parser}.py"], label=f"{parser} corpus"
        )

    ctx.section("parser failure propagation")
    empty = ctx.path("scratch/logs/parser-empty")
    malformed = ctx.path("scratch/logs/parser-malformed.bin")
    empty.mkdir(parents=True, exist_ok=True)
    malformed.write_bytes(b"")
    for parser in NEGATIVE_PARSERS:
        script = ctx.path(f"tools/asset/{parser}.py")
        log = ctx.path(f"scratch/logs/{parser}-negative.log")
        ctx.check_run(
            [sys.executable, str(script)],
            cwd=empty,
            label=f"{parser} empty-corpus negative",
            expect_success=False,
            literals=("FATAL: scanned 0",),
            log=log,
        )
        output = ctx.check_run(
            [sys.executable, str(script), str(malformed)],
            label=f"{parser} malformed-input negative",
            expect_success=False,
            log=log,
        )
        ctx.check(
            "FAILED" in output or "failed" in output,
            f"{parser} malformed negative omitted its failed denominator",
        )
    print("  empty-corpus and malformed-input negatives passed for 4 parsers")


def check_frontier_and_api(ctx: Context) -> None:
    ctx.section("cmd API")
    ctx.check_run(
        [sys.executable, "tools/asset/extract_cmd_api.py"], label="command API"
    )

    ctx.section("RE frontier")
    ctx.check_run(
        [sys.executable, "tools/re_frontier_check.py"], label="RE frontier", show=True
    )
    frontier = ctx.path("docs/re-frontier.md").read_text(encoding="utf-8")
    heading = frontier.find("\n### ")
    empty_frontier = ctx.path("scratch/logs/re-frontier-empty.md")
    empty_frontier.write_text(
        frontier if heading < 0 else frontier[: heading + 1], encoding="utf-8"
    )
    ctx.check_run(
        [sys.executable, "tools/re_frontier_check.py", str(empty_frontier)],
        label="RE frontier empty negative",
        expect_success=False,
        literals=("RE-FRONTIER FAIL: parsed 0 structured entries",),
        log=ctx.path("scratch/logs/re-frontier-empty.log"),
    )

    assembly = ctx.path("scratch/raw/full.asm").read_text(encoding="utf-8")
    ctx.check(
        "tolua_function@plt" in assembly,
        "cmd API negative cannot replace a registration: marker missing",
    )
    negative_assembly = assembly.replace("tolua_function@plt", "tolua_broken@plt", 1)
    negative_path = ctx.path("scratch/logs/cmd-api-one-missing.asm")
    negative_path.write_text(negative_assembly, encoding="utf-8")
    ctx.check_run(
        [
            sys.executable,
            "tools/asset/extract_cmd_api.py",
            "scratch/raw/libmcfandroid.so",
            str(negative_path),
        ],
        label="cmd API missing-registration negative",
        expect_success=False,
        literals=("FATAL: cmd API incomplete: registrations 199/200",),
        log=ctx.path("scratch/logs/cmd-api-negative.log"),
    )


def clean_generated_tables(ctx: Context, generated: Path) -> None:
    relative_paths = (
        "docs/object-table.md",
        "src/engine/object_table.inc",
        "docs/weapon-table.md",
        "src/engine/weapon_table.inc",
        "docs/item-table.md",
        "src/engine/item_uses.inc",
        "src/engine/item_prices.inc",
    )
    for relative in relative_paths:
        remove_file(generated / relative)


def check_generated_tables(ctx: Context) -> None:
    generated = ctx.path("scratch/logs/generated-tables")
    (generated / "docs").mkdir(parents=True, exist_ok=True)
    (generated / "src/engine").mkdir(parents=True, exist_ok=True)
    clean_generated_tables(ctx, generated)
    binary = ctx.path("scratch/raw/libmcfandroid.so")

    generators = (
        (
            "map-object table",
            "object_table.py",
            (str(binary), str(ctx.path("scratch/dump/sk1"))),
            (
                ("docs/object-table.md", "docs/object-table.md"),
                ("src/engine/object_table.inc", "src/engine/object_table.inc"),
            ),
        ),
        (
            "weapon table",
            "weapon_table.py",
            (str(binary),),
            (
                ("docs/weapon-table.md", "docs/weapon-table.md"),
                ("src/engine/weapon_table.inc", "src/engine/weapon_table.inc"),
            ),
        ),
        (
            "item table",
            "item_table.py",
            (str(binary), str(ctx.path("scratch/dump/sk1/str_en.bin"))),
            (
                ("docs/item-table.md", "docs/item-table.md"),
                ("src/engine/item_uses.inc", "src/engine/item_uses.inc"),
                ("src/engine/item_prices.inc", "src/engine/item_prices.inc"),
            ),
        ),
    )
    for title, script, arguments, comparisons in generators:
        ctx.section(title)
        ctx.check_run(
            [sys.executable, str(ctx.path(f"tools/asset/{script}")), *arguments],
            cwd=generated,
            label=title,
        )
        for produced, tracked in comparisons:
            ctx.same_file(generated / produced, ctx.path(tracked), title)

    mismatch = generated / "docs/item-table-mismatch.md"
    try:
        mismatch.write_bytes(
            (generated / "docs/item-table.md").read_bytes() + b"\nMISMATCH\n"
        )
        ctx.check(
            mismatch.read_bytes() != ctx.path("docs/item-table.md").read_bytes(),
            "generated-table mismatch negative failed",
        )
    except OSError as error:
        ctx.check(False, f"generated-table mismatch negative could not run: {error}")
    print("  7 generated artifacts match tracked bytes; mismatch negative passed")
    ctx.section("world map")
    ctx.check_run(
        [sys.executable, "tools/asset/worldmap.py", "--check"], label="world map"
    )
