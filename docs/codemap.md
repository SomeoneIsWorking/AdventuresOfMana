# Adventures of Mana codemap

The host composes independent engine, asset, rendering, UI, and platform owners. Capability status
lives in `docs/project-state.md`; reverse-engineering evidence lives in `docs/re-frontier.md` and the
format-specific documents.

## Layer map

```text
run.sh / platform package
        |
host composition and interaction
        |---------------- title/UI presentation
        |---------------- SDL3 GPU presentation
        |
native engine and Lua bridge
        |
MCF archive and asset formats
        |
player-supplied Adventures of Mana files
```

## Annotated source tree

```text
src/
  engine/   native game state, audio, event boxes, and Lua command bridge
  host/     application composition, interaction, navigation, UI, images, and SDL3 GPU rendering
  mcf/      archive and binary asset formats
  tools/    focused native renderer and geometry discriminators
shaders/
  src/      authored portable HLSL sources
  generated/ tracked SPIR-V, DXIL, and MSL runtime inputs
tools/
  asset/    Python asset-format inspection and generation
  ci.py     asset-free product build and CI discriminator
docs/       product intent, factual state, ownership, RE evidence, and format documents
```

## Ownership

| Subsystem | Responsibility | Current or target location | Entry point | Deep doc |
| --- | --- | --- | --- | --- |
| Application composition | Wire engine, rendering, interaction, audio, and diagnostics without owning their implementations | `src/host/main.cpp`, with further extraction into cohesive `src/host/` modules | `main` | `docs/renderer-architecture.md` |
| Host configuration | Own typed command-line, environment, persistence, and platform defaults | target dedicated modules under `src/host/`; currently mixed into `src/host/main.cpp` | target configuration composition API | `docs/project-goals.md` |
| Logging | Own configurable diagnostic routing and channel policy | external Lucent with call sites in `src/` | `lucent::config::set_prefix` | Lucent documentation |
| Native engine | World state, authored game rules, actors, events, modes, and audio | `src/engine/` | `engine::World`, `engine::Script` | `docs/script-data-model.md` |
| Lua command bridge | Bind authored Lua scripts to native engine contracts | `src/engine/script.cpp` | `engine::Script` | `docs/cmd-api.md` |
| Game-file formats | Read MPK, LHA, PNG, and retained model/texture data | `src/mcf/` | `mcf::Archive` | `docs/mpk-format.md`, `docs/assets.md` |
| CPU render snapshot | Freeze engine state and resolve assets, cameras, poses, UI, sprites, and overlays | `src/host/render_*.{h,cpp}` | `BuildRenderSnapshot` | `docs/renderer-architecture.md` |
| GPU runtime | Own SDL3 GPU device, pipelines, uploads, scene submission, presentation, and readback | `src/host/gpu_*.{h,cpp}` | `host::RuntimeRenderer` | `docs/renderer-architecture.md` |
| Title and game UI | Build title, dialogue, HUD, sprite, and fade inputs independently of the GPU backend | `src/host/title_ui.*`, `src/host/game_ui_content.*`, `src/host/render_ui.*` | `BuildTitleUi` | `docs/renderer-architecture.md` |
| Interaction and navigation | Convert host actions into engine operations and own route-driving policy | `src/host/interaction.*`, `src/host/navigation.*`, `src/host/story_driver.*` | `host::HandleInteraction` | `docs/script-data-model.md` |
| Shader sources and pack | Produce backend-specific runtime shaders from one HLSL source set | `shaders/`, `tools/embed_shader_pack.py` | `embed_shader_pack.py` | `docs/renderer-architecture.md` |
| Native discriminators | Exercise renderer, asset upload, UI, and generated-normal boundaries in small native executables | `src/tools/` | each self-test executable | `docs/renderer-architecture.md` |
| Asset RE tooling | Inspect player-supplied formats and generate reviewed retained tables | `tools/asset/` | individual Python CLIs | format documents under `docs/` |
| Asset-free CI | Configure and build the shipping executable and exercise boundaries needing no game data | `tools/ci.py`, `.github/workflows/ci.yml` | `ci.py:main` | `docs/project-state.md` |
| Local real-data verification | Exercise the exact corpus and runtime using player-supplied files | `tools/verify.py`, `tools/verification/` | `verify.py:main` | `docs/re-frontier.md` |
| Android build/package mechanics | Shared NDK dependency prefix, runtime staging, package inspection, and emulator policy | external shared android-port repository | shared Android-port CLI | shared Android-port documentation |
| Android runtime mechanics | Shared SDL Activity, SAF staging, touch contacts, and platform lifecycle | external Lucent | Lucent Android API | Lucent documentation |
| Android title application | Package identity, JNI composition, complete-install validation, touch actions/UI, and Gradle application | future title-owned Android platform directory | target title Activity and `libmain` | `docs/project-goals.md` |
| Desktop packaging and setup | Per-platform bundle/package, native file picker, persistent configuration, and save location | future title-owned Linux, macOS, and Windows platform directories | target platform launcher | `docs/project-goals.md` |

## Where does new work go?

| Responsibility | Owner |
| --- | --- |
| Asset parser or archive behavior | `src/mcf/`; matching inspection/generation CLI under `tools/asset/` |
| Gameplay, actors, events, Lua command semantics | `src/engine/` |
| Input meaning or route policy | `src/host/interaction.*` or `src/host/navigation.*` |
| Frame snapshot or CPU presentation data | relevant `src/host/render_*` owner |
| SDL3 GPU resources or draw submission | relevant `src/host/gpu_*` owner |
| Game/title UI content | `src/host/title_ui.*`, `game_ui_content.*`, or `render_ui.*` |
| Configuration parsing or environment lookup | future dedicated host configuration owner |
| Diagnostics and log routing | Lucent; remove the ratcheted direct standard-error debt in `src/host/main.cpp` |
| Reusable Android build/package mechanics | `shared/android-port`, then consume it here |
| Reusable Android runtime mechanics | Lucent, then consume it here |
| Adventures of Mana Android identity, validation, JNI, touch meaning, and layout | future title-owned Android platform directory |
| CI orchestration without game data | `tools/ci.py` |
| Full local real-data verification | `tools/verify.py` and the cohesive modules under `tools/verification/` |
