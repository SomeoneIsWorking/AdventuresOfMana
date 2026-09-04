"""Shipping gameplay scenarios and runtime self-tests."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from verification.support import Context


@dataclass(frozen=True)
class Scenario:
    title: str
    arguments: tuple[str, ...]
    log_name: str
    literals: tuple[str, ...] = ()
    regexes: tuple[str, ...] = ()
    counts: Mapping[str, int] | None = None
    absent: tuple[str, ...] = ()
    expect_success: bool = True


def run_scenario(ctx: Context, scenario: Scenario) -> str:
    ctx.section(scenario.title)
    return ctx.check_run(
        ["build/mana", *scenario.arguments],
        label=scenario.title,
        literals=scenario.literals,
        regexes=scenario.regexes,
        counts=scenario.counts,
        absent=scenario.absent,
        expect_success=scenario.expect_success,
        log=ctx.path(f"scratch/logs/{scenario.log_name}"),
    )


def check_opening_gameplay(ctx: Context) -> None:
    screenshots = ctx.path("scratch/screenshots")
    screenshots.mkdir(parents=True, exist_ok=True)
    common_silent = ("video driver: offscreen", "audio decoded 0 sounds / 0 frames")
    scenarios = (
        Scenario(
            "unmet stop-room negative",
            (
                "--room",
                "M0001_00_00",
                "--stop-room",
                "M0099_99_99",
                "--screenshot",
                str(screenshots / "stop-room-negative.png"),
                "--warmup",
                "1",
                "--no-window",
                "--no-audio",
            ),
            "stop-room-negative.log",
            literals=("requested stop room M0099_99_99 was not reached",),
            expect_success=False,
        ),
        Scenario(
            "opening-room lifecycle",
            (
                "--no-audio",
                "--screenshot",
                str(screenshots / "opening-room-lifecycle.png"),
                "--warmup",
                "600",
                "--auto-advance",
            ),
            "opening-room-lifecycle.log",
            literals=(
                "started M0001_00_00 Init coroutine",
                'text] message: "Arena Guard:',
                "enemy stats: 1 from enemydat.bin, 0 with no table entry",
                "loaded late actor _BOSS model B0000_00",
                "scripted movement began for _BOSS",
            ),
        ),
        Scenario(
            "opening-boss attack path",
            (
                "--no-audio",
                "--screenshot",
                str(screenshots / "opening-boss-attack.png"),
                "--warmup",
                "600",
                "--auto-advance",
                "--walk-to",
                "30",
                "30",
            ),
            "opening-boss-attack.log",
            literals=("scripted map collision for _BOSS",),
            regexes=(r"-> [1-9][0-9]* landed hits", r"player took [1-9][0-9]* damage"),
            absent=("started EnemyDead coroutine",),
        ),
        Scenario(
            "opening-boss death progression",
            (
                "--no-audio",
                "--screenshot",
                str(screenshots / "opening-boss-death.png"),
                "--warmup",
                "2200",
                "--auto-advance",
                "--auto-attack",
                "--walk-to",
                "30",
                "30",
            ),
            "opening-boss-death.log",
            literals=(
                "MainPlayer killed _BOSS",
                "mapjump -> M0001_00_02",
                "started M0001_00_02 Init coroutine",
                'text] message: "Sumo:\\nDon\'t die on me, Will!"',
            ),
            regexes=(
                r"player attack tested [1-9][0-9]* volume pairs, produced [1-9][0-9]* geometric overlaps",
            ),
            counts={"started EnemyDead coroutine": 1},
        ),
        Scenario(
            "free room door",
            (
                "--no-audio",
                "--room",
                "M0001_00_02",
                "--spawn",
                "165",
                "210",
                "--walk-to",
                "165",
                "-30",
                "--auto-advance",
                "--screenshot",
                str(screenshots / "free-door.png"),
                "--warmup",
                "300",
            ),
            "free-door.log",
            literals=("room exit 0 -> M0001_00_01", "ended in M0001_00_01"),
        ),
        Scenario(
            "open room edge",
            (
                "--no-audio",
                "--room",
                "M0001_00_01",
                "--spawn",
                "165",
                "135",
                "--walk-to",
                "165",
                "-30",
                "--screenshot",
                str(screenshots / "open-room-edge.png"),
                "--warmup",
                "300",
            ),
            "open-room-edge.log",
            literals=("room exit 0 -> M0001_00_00", "ended in M0001_00_00"),
        ),
        Scenario(
            "locked room door",
            (
                "--no-audio",
                "--room",
                "M0001_00_01",
                "--spawn",
                "165",
                "60",
                "--walk-to",
                "165",
                "300",
                "--screenshot",
                str(screenshots / "key-door.png"),
                "--warmup",
                "240",
            ),
            "key-door.log",
            literals=("ended in M0001_00_01",),
            absent=("room exit",),
        ),
        Scenario(
            "continuous opening story",
            (
                "--opening-story",
                "--screenshot",
                str(screenshots / "opening-story-fallback.png"),
                "--warmup",
                "5000",
            ),
            "opening-story.log",
            literals=(
                'message: "Arena Guard:\\nDraw your blade, boy!',
                'message: "Sumo:\\nI guess it\'s now or never!"',
                "entered event box 'out_01'",
                "scripted movement began for SHADOW",
                "room exit 1 -> M0001_01_03",
                "room exit 2 -> M0001_01_04",
                "room exit 3 -> M0001_00_04",
                "mapjump -> M0000_05_06 at (100,0,130)",
                'message: "Sumo:\\nI-I\'m...alive! But where am I?"',
                "ended in M0000_05_06",
                "end state: sccnt=10, eventScene=0, cinema=false, player-control=true, 0 live coroutine(s)",
            ),
            counts={"MainPlayer killed _BOSS": 2},
        ),
        Scenario(
            "continuous route to Bogard",
            (
                "--opening-story",
                "--continue-story",
                "--stop-room",
                "M0010_00_01",
                "--screenshot",
                str(screenshots / "bogard-story-fallback.png"),
                "--warmup",
                "4000",
            ),
            "bogard-story.log",
            literals=(
                "room exit 3 -> M0000_06_04",
                "room exit 2 -> M0000_06_05",
                "entered event box 'in_01'",
                "mapjump -> M0010_00_01 at (150,0,195) arrow 0",
                "reached requested stop room M0010_00_01",
                *common_silent[1:],
            ),
            counts={"traversed event wall 1 -> 2": 3},
        ),
        Scenario(
            "continuous route through heroine encounter",
            ("--opening-story", "--continue-story", "--stop-sccnt", "12"),
            "heroine-story.log",
            literals=(
                "enemy stats: 3 from enemydat.bin, 0 with no table entry",
                "all live enemies defeated; started EnemyDead coroutine",
                "reached settled scenario state sccnt=12",
                "end state: sccnt=12, eventScene=0, cinema=false, player-control=true, 0 live coroutine(s)",
                *common_silent,
            ),
            counts={
                "traversed event wall 1 -> 2": 5,
                "traversed event wall 2 -> 1": 4,
                "engine-placed (script gave 0,0, extent 0)": 3,
                "MainPlayer killed enemy3_": 3,
            },
        ),
        Scenario(
            "continuous heroine return to Bogard",
            ("--opening-story", "--continue-story", "--stop-sccnt", "14"),
            "bogard-heroine-story.log",
            literals=(
                "restored PARTY_HEROINE after room load",
                'message: "Wait. That pendant you\'re wearing... Is that...?"',
                'message: "With a mattock in hand, a young lad of Sumo\'s strength should make quick work of the rocks."',
                "reached settled scenario state sccnt=14",
                "end state: sccnt=14, eventScene=0, cinema=false, player-control=true, 0 live coroutine(s)",
                "party id 1 is PARTY_HEROINE alive",
                *common_silent,
            ),
        ),
        Scenario(
            "continuous Matock chest acquisition",
            ("--opening-story", "--continue-story", "--stop-item", "17"),
            "matock-story.log",
            literals=(
                "room exit 0 -> M0010_00_00",
                "opened box and acquired item 17",
                "reached settled requested item 17",
                *common_silent,
            ),
        ),
        Scenario(
            "continuous post-Matock route through Kett scenario 15",
            ("--opening-story", "--continue-story", "--stop-sccnt", "15"),
            "post-matock-story.log",
            literals=(
                "opened box and acquired item 17",
                "mapjump -> M0011_00_00",
                "5 use(s) remain",
                "room exit 2 -> M0011_00_01",
                "room exit 2 -> M0011_00_02",
                "completed authored post-Matock cave crossing through M0011_00_02/in_1",
                "mapjump -> M0012_01_01",
                "entered event box 'bed_01'",
                "You receive the Book of Curing.",
                "reached settled scenario state sccnt=15",
                *common_silent,
            ),
            counts={"used Mattock weapon kind 6 on breakable object id 9": 2},
        ),
    )
    for scenario in scenarios:
        run_scenario(ctx, scenario)


def check_hydra_story(ctx: Context) -> None:
    literals = (
        "entered event box 'out_1'",
        "mapjump -> M0000_10_09 at (165,0,135) arrow 2",
        "room exit 1 -> M0000_11_09",
        "room exit 2 -> M0000_13_10",
        "Warrior -> level 2",
        "bought and equipped Keyring item 18 from Motie's authored shop",
        "equipped sub-item 30 in button slot 5",
        "opened box and acquired item 30",
        "room exit 1 -> M0000_14_06",
        "room exit 2 -> M0000_14_07",
        "room exit 2 -> M0000_14_08",
        "entered event box 'in_01'",
        "mapjump -> M0013_03_01 at (225,0,45) arrow 3",
        "room exit 0 -> M0013_03_00",
        "room exit 3 -> M0013_02_00",
        "entered event box 'sw_01'",
        "entered event box 'down_1'",
        "mapjump -> M0013_00_04 at (75,0,75) arrow 2",
        "mapjump grounding at local (75.0,75.0): point floor=true (90.0); scanned 2 touchable boxes, 0 within body radius, 0 owned a collision floor; chose 90.0",
        "entered event box 'left_1'",
        "mapjump -> M0013_02_00 at (75,0,45) arrow 1",
        "room exit 3 -> M0013_01_00",
        "used Mattock weapon kind 6 on breakable object id 9 at (225.0,135.0); 4 use(s) remain",
        "entered event box 'down_01'",
        "mapjump -> M0013_06_05 at (255,0,75) arrow 3",
        "entered lone WALL_UP volume at floor 330.0",
        "opening wall-plane route in M0013_06_05 to 'up_01'",
        "entered event box 'up_01'",
        "mapjump -> M0013_01_00 at (225,0,45) arrow 3",
        "room exit 3 -> M0013_00_00",
        "used equipped key item 18 from slot 4 to open room side 0",
        "room exit 0 -> M0013_02_01",
        "mapjump -> M0013_11_00 at (225,0,45) arrow 3",
        "entered event box 'Recovery'",
        "completed the authored Hydra recovery spring",
        "mapjump -> M0013_02_01 at (225,0,45) arrow 3",
        "room exit 2 -> M0013_00_02",
        "opening wall-plane route in M0013_06_05 from lone WALL_UP via 'wall_02b'",
        "entered event box 'wall_02b'",
        "room exit 3 -> M0013_05_05",
        "mapjump -> M0013_09_00 at (255,0,75) arrow 2",
        "used equipped key item 18 from slot 4 to open room side 1",
        "room exit 1 -> M0013_09_01",
        "entered event box 'sw_02'",
        "mapjump -> M0013_08_04 at (75,0,45) arrow 2",
        "room exit 1 -> M0013_09_04",
        "loaded late actor _BOSS model B0001_00",
        "MainPlayer killed _BOSS",
        'message: "\\nYou slay the Hydra!"',
        "opened box and acquired item 505",
        "equipped sub-item 31 in button slot 6",
        "opened box and acquired item 31",
        "mapjump -> M0000_14_08 at (165,0,75) arrow 2",
        "room exit 2 -> M0000_14_09",
        "room exit 3 -> M0000_10_09",
        "mapjump -> M0012_01_01 at (150,0,205) arrow 0",
        "loaded late actor enemy123_1 model B0023_00",
        "MainPlayer killed enemy123_1",
        "mapjump -> M0012_06_00 at (225,0,45) arrow 3",
        "entered event box 'sw_1'",
        "mapjump -> M0012_10_02 at (225,0,195) arrow 3",
        "room exit 0 -> M0012_11_00",
        "opened box and acquired item 104",
        "reached settled scenario state sccnt=20",
        "video driver: offscreen",
        "audio decoded 0 sounds / 0 frames",
    )
    run_scenario(
        ctx,
        Scenario(
            "continuous Hydra recovery, return, and Chain Flail story",
            ("--opening-story", "--continue-story", "--stop-sccnt", "20"),
            "silver-key-story.log",
            literals=literals,
            counts={"MainPlayer killed enemy5_": 5},
            absent=("opening route in M0013_08_04 reached waypoint",),
        ),
    )
    run_scenario(
        ctx,
        Scenario(
            "locked-door headless negative",
            (
                "--opening-story",
                "--room",
                "M0013_08_01",
                "--walk-to",
                "360",
                "135",
                "--stop-room",
                "M0099_99_99",
            ),
            "locked-door-negative.log",
            literals=(
                "opening route blocked for 120 frames at locked room side 1 in M0013_08_01; accepted key ids are 18/30/37, equipped item buttons are [0,0,0,0]",
                "audio decoded 0 sounds / 0 frames",
            ),
            expect_success=False,
        ),
    )


def check_runtime_selftests(ctx: Context) -> None:
    tests: Sequence[tuple[str, tuple[str, ...], tuple[str, ...]]] = (
        ("combat", ("--combat-selftest",), ("SELFTEST:",)),
        ("event-box", ("--eventbox-selftest",), ("SELFTEST:",)),
        (
            "camera",
            ("--camera-selftest",),
            (
                "TRACKER SELFTEST: 7 cases, 0 failures",
                "SNAPSHOT SELFTEST: 3 cases, 0 failures",
                "SELFTEST: 6 cases, 0 failures",
            ),
        ),
        ("scripted movement", ("--movement-selftest",), ("SELFTEST:",)),
        ("player", ("--player-selftest",), ("SELFTEST:",)),
        ("inventory", ("--inventory-selftest",), ("SELFTEST:",)),
        ("AI", ("--ai-selftest",), ("SELFTEST:",)),
        ("mode", ("--mode-selftest",), ("SELFTEST:",)),
        ("PNG", ("--png-selftest",), ("SELFTEST:",)),
        ("English text", ("--text-selftest", "--lang", "en"), ("SELFTEST:", "sweep")),
        ("Japanese text", ("--text-selftest", "--lang", "ja"), ("SELFTEST:", "sweep")),
    )
    for label, arguments, literals in tests:
        run_scenario(
            ctx,
            Scenario(
                f"{label} self-test",
                arguments,
                f"{label.lower().replace(' ', '-')}-selftest.log",
                literals=literals,
            ),
        )
    run_scenario(
        ctx,
        Scenario(
            "room census",
            ("--no-audio", "--room-census"),
            "room-census.log",
            regexes=(r"^\[census\]",),
        ),
    )


def check_gameplay(ctx: Context) -> None:
    check_opening_gameplay(ctx)
    check_hydra_story(ctx)
    check_runtime_selftests(ctx)
