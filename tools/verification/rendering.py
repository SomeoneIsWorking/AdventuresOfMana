"""Build, GPU, shader, and shipping presentation verification phases."""

from __future__ import annotations

import sys
from pathlib import Path

from verification.support import Context, runtime_preflight

SHADER_SOURCES = (
    "solid.vert",
    "solid.frag",
    "overlay.vert",
    "overlay.frag",
    "textured.vert",
    "textured.frag",
    "skinned.vert",
    "ui.vert",
    "ui.frag",
    "sprite.vert",
    "sprite.frag",
)
SHADER_EXTENSIONS = ("spv", "dxil", "msl")


def build_and_check_gpu(ctx: Context) -> None:
    ctx.section("build shipping runtime")
    ctx.must_run(
        [
            "cmake",
            "--build",
            "build",
            "--target",
            "mana",
            "mana_gpu_selftest",
            "mana_gpu_asset_selftest",
            "mana_gpu_ui_selftest",
            "mana_render_normals_selftest",
            "--parallel",
            "2",
        ]
    )
    ctx.path("scratch/logs").mkdir(parents=True, exist_ok=True)

    ctx.section("generated surface-normal self-test")
    ctx.must_run(["build/mana_render_normals_selftest"])

    ctx.section("SDL3 GPU offscreen device self-test")
    ctx.must_run(["build/mana_gpu_selftest"])
    negative_controls = (
        (
            "readback",
            "--negative-control",
            "gpu-readback-negative.log",
            "magenta clear scanned 12 pixels, 12 mismatched",
        ),
        (
            "pipeline",
            "--pipeline-negative-control",
            "gpu-pipeline-negative.log",
            "PIPELINE SELFTEST FAIL: scanned 48 pixels, 48 mismatched",
        ),
        (
            "overlay",
            "--overlay-negative-control",
            "gpu-overlay-negative.log",
            "OVERLAY SELFTEST FAIL: scanned 12 pixels, 12 mismatched",
        ),
    )
    for label, option, log_name, expected in negative_controls:
        result = ctx.run(
            ["build/mana_gpu_selftest", option],
            log=ctx.path(f"scratch/logs/{log_name}"),
            show=False,
        )
        ctx.require(result.returncode != 0, f"GPU {label} negative returned success")
        ctx.require(
            expected in (result.stdout or ""), f"GPU {label} negative did not fire"
        )
    print("  GPU readback, pipeline, and overlay negatives passed")


def check_shader_pack(ctx: Context) -> None:
    ctx.section("portable shader pack")
    regenerated = ctx.path("scratch/logs/shader-generated")
    ctx.must_run(
        ["tools/compile_shaders.sh"], environment={"OUTPUT_DIR": str(regenerated)}
    )
    packed = ctx.path("scratch/logs/shader-pack.inc")
    ctx.must_run(
        [
            sys.executable,
            "tools/embed_shader_pack.py",
            "--input-dir",
            str(regenerated),
            "--output",
            str(packed),
        ]
    )
    for source in SHADER_SOURCES:
        for extension in SHADER_EXTENSIONS:
            artifact = f"{source}.{extension}"
            ctx.require(
                (regenerated / artifact).read_bytes()
                == ctx.path(f"shaders/generated/{artifact}").read_bytes(),
                f"regenerated shader differs: {artifact}",
            )
    missing_log = ctx.path("scratch/logs/shader-pack-negative.log")
    result = ctx.run(
        [
            sys.executable,
            "tools/embed_shader_pack.py",
            "--input-dir",
            "scratch/logs/DOES_NOT_EXIST",
            "--output",
            "scratch/logs/shader-pack-missing.inc",
        ],
        log=missing_log,
        show=False,
    )
    ctx.require(result.returncode != 0, "missing shader-pack negative returned success")
    ctx.require(
        "scanned 0 artifacts, expected 33; 33 missing" in (result.stdout or ""),
        "missing shader-pack negative did not report its denominator",
    )
    print("  33/33 artifacts regenerate exactly; missing-pack negative passed")


def require_real_data(ctx: Context) -> Path:
    game = ctx.path("build/mana")
    asset_directory = ctx.path("scratch/raw/assets")
    source_binary = ctx.path("scratch/raw/libmcfandroid.so")
    ready, message = runtime_preflight(game, asset_directory, source_binary)
    ctx.require(ready, f"FATAL: {message}")
    archive = asset_directory / "sk1/sk1.mpk"
    ctx.require(
        archive.is_file(),
        f"FATAL: {archive} is missing; corpus identity cannot be verified",
    )
    ctx.must_run(
        [
            sys.executable,
            "tools/asset/mpk.py",
            str(archive),
            "--check-dir",
            "scratch/dump",
        ]
    )
    return archive


def check_runtime_preflight_negatives(ctx: Context) -> None:
    ctx.section("runtime preflight negatives")
    fixtures = (
        (
            ctx.path("scratch/logs/DOES_NOT_EXIST"),
            ctx.path("scratch/raw/assets"),
            ctx.path("scratch/raw/libmcfandroid.so"),
            "0 gameplay checks ran",
        ),
        (
            ctx.path("build/mana"),
            ctx.path("scratch/logs/DOES_NOT_EXIST"),
            ctx.path("scratch/raw/libmcfandroid.so"),
            "0 gameplay checks ran",
        ),
        (
            ctx.path("build/mana"),
            ctx.path("scratch/raw/assets"),
            ctx.path("scratch/logs/DOES_NOT_EXIST"),
            "0 static extraction checks ran",
        ),
    )
    for game, assets, binary, expected in fixtures:
        ready, message = runtime_preflight(game, assets, binary)
        ctx.check(not ready, "runtime preflight negative unexpectedly passed")
        ctx.check(
            expected in message, f"runtime preflight negative omitted {expected!r}"
        )
    print("  missing game, assets, and source-binary negatives passed")


def check_shipping_renderers(ctx: Context, archive: Path) -> None:
    screenshots = ctx.path("scratch/screenshots")
    logs = ctx.path("scratch/logs")
    screenshots.mkdir(parents=True, exist_ok=True)

    ctx.section("SDL3 GPU shipping-font UI pipeline")
    ui_capture = screenshots / "sdl3-gpu-ui.png"
    ctx.must_run(
        ["build/mana_gpu_ui_selftest", "--capture", str(ui_capture), str(archive)]
    )
    ctx.require(ui_capture.stat().st_size > 0, "UI capture wrote no bytes")
    ui_negative = ctx.run(
        ["build/mana_gpu_ui_selftest", "--atlas-negative-control", str(archive)],
        log=logs / "gpu-ui-atlas-negative.log",
        show=False,
    )
    ctx.require(ui_negative.returncode != 0, "UI atlas negative returned success")
    ctx.require(
        "UI SELFTEST FAIL: atlas negative substituted solid glyph quads"
        in (ui_negative.stdout or ""),
        "UI atlas negative did not fire",
    )

    ctx.section("running boot/title UI consumer")
    title_capture = screenshots / "sdl3-gpu-title.png"
    ctx.check_run(
        [
            "build/mana",
            "--boot",
            "--title-phase",
            "menu",
            "--shot-mode",
            "ModeTitle",
            "--shot-delay",
            "2",
            "--screenshot",
            str(title_capture),
            "--no-audio",
        ],
        label="running title",
        log=logs / "sdl3-gpu-title.log",
        literals=(
            "video driver: offscreen",
            "windowless run: 0 SDL windows",
            f"wrote {title_capture} during ModeTitle",
            "audio decoded 0 sounds / 0 frames",
        ),
    )
    ctx.nonempty_file(title_capture, "running title")

    ctx.section("SDL3 GPU shipping-asset pipeline")
    scene = screenshots / "sdl3-gpu-scene.png"
    vanilla = screenshots / "sdl3-gpu-scene-vanilla.png"
    ctx.must_run(
        [
            "build/mana_gpu_asset_selftest",
            "--capture-pair",
            str(scene),
            str(vanilla),
            str(archive),
        ]
    )
    ctx.nonempty_file(scene, "enhanced scene")
    ctx.nonempty_file(vanilla, "vanilla scene")
    ctx.check(
        scene.read_bytes() != vanilla.read_bytes(), "scene captures are identical"
    )
    missing_directory = logs / "DOES_NOT_EXIST"
    ctx.require(not missing_directory.exists(), "PNG negative path unexpectedly exists")
    ctx.check_run(
        [
            "build/mana_gpu_asset_selftest",
            "--capture",
            str(missing_directory / "scene.png"),
            str(archive),
        ],
        label="PNG missing-directory negative",
        expect_success=False,
        literals=(f"cannot open PNG '{missing_directory}/scene.png'",),
        log=logs / "png-write-negative.log",
    )
    ctx.check_run(
        ["build/mana_gpu_asset_selftest", "--negative-control", str(archive)],
        label="shipping asset negative",
    )

    ctx.section("running SDL3 GPU scene/UI/fade consumer")
    runtime_capture = screenshots / "live-sdl3-gpu.png"
    ctx.check_run(
        [
            "build/mana",
            "--room",
            "M0001_00_00",
            "--screenshot",
            str(runtime_capture),
            "--fade-test",
            "--warmup",
            "30",
            "--no-audio",
        ],
        label="running scene/UI/fade",
        log=logs / "live-sdl3-gpu.log",
        literals=(
            "video driver: offscreen",
            "runtime driver:",
            "windowless run: 0 SDL windows",
            f"wrote {runtime_capture}",
            "audio decoded 0 sounds / 0 frames",
        ),
    )
    ctx.nonempty_file(runtime_capture, "running scene/UI/fade")
