# Project state

This is the factual capability inventory for the native Adventures of Mana port.

## Comparison baseline

The baseline is the original Adventures of Mana Android release
`com.square_enix.adventures` v1.1.4 running its ARM64 MCF engine. This project replaces that runtime
with native host code while consuming the player's original game data and scripts.

## Current focus

None: the project is abandoned (2026-12-23). A new port of this game would better start from the
PS Vita version than from the Android one, though the two differ little.

## Capability inventory

| ID | Capability or outcome | State | Factual dependency | Goals |
| --- | --- | --- | --- | --- |
| S001 | Original game-file provisioning and identity validation | partial | — | G001, G003 |
| S002 | MPK and authored asset-format consumption | verified | S001 | G001 |
| S003 | Lua script and native command bridge | partial | S001, S002 | G001 |
| S004 | World traversal and authored story flow | partial | S002, S003 | G001 |
| S005 | Player, actor, combat, and enemy behavior | partial | S002, S003 | G001 |
| S006 | SDL3 GPU world and character rendering | partial | S002 | G001, G002 |
| S007 | Title, dialogue, HUD, and menu UI | partial | S002, S003, S006 | G001, G002 |
| S008 | Music and sound effects | partial | S001, S002 | G001, G002 |
| S009 | Keyboard and controller interaction | partial | S004 | G002 |
| S010 | Linux x86-64 native product | partial | S001, S002, S003, S004, S005, S006, S007, S008, S009 | G003 |
| S011 | macOS arm64 native product | missing | S001, S002, S003, S004, S005, S006, S007, S008, S009 | G003 |
| S012 | Windows x64 native product | missing | S001, S002, S003, S004, S005, S006, S007, S008, S009 | G003 |
| S013 | Asset-free hosted product CI | partial | S010 | G003, G004 |
| S014 | Android arm64 application and package | missing | S001, S002, S003, S004, S005, S006, S007, S008, S009 | G002, G003 |
| S015 | Persistent saves, settings, and no-terminal setup | missing | S001, S007, S009 | G001, G002, G003 |
| S016 | Complete local real-data verification | partial | S001, S002, S003, S004, S005, S006, S007, S008, S009 | G004 |
| S017 | Cohesive host and tooling structure | partial | — | G004 |
| S018 | Mechanical format, lint, and structure quality gate | partial | S017 | G004 |
| S019 | Typed configuration and centralized logging | partial | S017 | G004 |

### S001 — Game-file provisioning

The executable accepts an MPK path and refuses a missing archive by name. The checkout supports a
developer environment variable or a drop-in extracted tree, but packaged native file selection,
complete-install identity validation, persistence, and bounded ZIP intake are absent.

Evidence: `tools/ci.py` exercises the shipping executable's missing-archive rejection.
Gap: player-facing provisioning and complete-install validation are missing.

### S002 — Asset formats

The native MPK, texture, model, motion, collision, room, string, and table paths are exercised by
the local real-data verifier with explicit denominators and negative inputs.

Evidence: `tools/asset/`, `docs/assets.md`, and the exact-corpus checks in `tools/verify.py`.

### S003 — Script bridge

The port registers the recovered 200-command Lua interface and executes authored room scripts.
Several commands and complete end-to-end game coverage remain incomplete.

Evidence: `docs/cmd-api.md` and `src/engine/script.cpp`.
Gap: full command semantics and complete script-driven game conformance are not established.

### S004 — World and story

Room loading, event boxes, transitions, and substantial continuous story scenarios work against
original data. The complete game is not verified from new game to ending.

Evidence: `src/engine/world.cpp`, `src/host/story_driver.cpp`, and `docs/re-frontier.md`.
Gap: complete authored progression coverage remains missing.

### S005 — Gameplay behavior

Movement, collision, combat, inventory, player statistics, actors, and selected boss behavior are
implemented. Enemy AI, route behavior, and other engine-owned rules remain partial.

Evidence: `src/engine/`, `src/host/interaction.cpp`, and `src/host/navigation.cpp`.
Gap: remaining engine behavior must be recovered and verified rather than approximated.

### S006 — Rendering

SDL3 GPU owns the shipping world/title path with tracked SPIR-V, DXIL, and MSL shader artifacts.
Focused native and real-asset tests cover important paths, but complete scene/effect fidelity is not
established.

Evidence: `docs/renderer-architecture.md`, `src/host/gpu_*`, and `src/tools/gpu_*`.
Gap: complete rendering fidelity and platform product builds remain open.

### S007 — UI

The title sequence, dialogue, HUD, name entry, and selected menus render through the shipping GPU
path. Save/load and remaining interactive screens are absent or partial.

Evidence: `src/host/title_ui.cpp`, `src/host/game_ui_content.cpp`, and `src/engine/mode.cpp`.
Gap: all authored screens and save/load integration are not complete.

### S008 — Audio

Original Ogg Vorbis music and sound effects decode and the scripts can trigger them. Platform audio
coverage and complete authored playback behavior are not established.

Evidence: `src/engine/audio.cpp` and the local `--audio-selftest` path.
Gap: complete platform and in-game audio conformance remains open.

### S009 — Input

Desktop keyboard interaction is implemented and SDL exposes controller input infrastructure. The
complete controller mapping, remapping UX, and Android touch layer are not verified.

Evidence: `src/host/interaction.cpp` and the executable help path.
Gap: controller and authored mobile touch delivery remain incomplete.

### S010 — Linux product

The native `mana` executable builds and its asset-free boundary executes on Linux. A hosted CI run
of the newly added workflow is still required before Linux delivery can be called verified.

Evidence: local Clang/Ninja build and `python tools/ci.py`.
Gap: hosted workflow evidence and player packaging/setup are missing.

### S011 — macOS product

No macOS product build, application bundle, first-run setup, or runtime evidence exists. The global
GLES2 inspection dependency and other host assumptions have not been separated from the shipping
target.

Missing capability: an Apple Silicon application build and bundle.
Gap: implement and verify an Apple Silicon product boundary before adding macOS CI.

### S012 — Windows product

No Windows product build, dependency contract, first-run setup, or runtime evidence exists.

Missing capability: a Windows x64 application build and package.
Gap: implement and verify the Windows native product boundary before adding Windows CI.

### S013 — Hosted CI

`.github/workflows/ci.yml` builds the real Linux `mana` executable without game assets, runs the
native normals discriminator, executes the product help path, and proves missing game data is
rejected. The workflow uses a full-history credential-free read-only checkout and immutable actions.

Evidence: `tools/ci.py` passes locally against a clean CI build directory.
Gap: the workflow has not yet completed on a hosted runner; unsupported platforms have no fake jobs.

### S014 — Android application

No Activity, JNI composition, package identity, Gradle application, title file validator, touch UI,
or APK exists. `shared/android-port` can provide the dependency prefix and package mechanics, and
Lucent can provide shared runtime mechanics, but the title-owned application boundary is absent.

Missing capability: an installable Adventures of Mana arm64-v8a application package.
Gap: implement the title-owned Android application and consume the shared owners before adding a
real arm64-v8a build/package CI job.

### S015 — Saves, settings, and setup

Continue/load remain unavailable and configuration is developer-oriented. There is no OS user-data
save/config owner or packaged Browse flow on any platform.

Missing capability: persistent saves, typed user settings, and no-terminal game-file selection.
Gap: recover the save contract and implement native per-platform persistence and setup.

### S016 — Real-data verification

The local verifier runs broad exact-corpus and gameplay checks with user-supplied files, refuses
missing inputs, and is split into cohesive Python modules. It cannot yet establish complete game
conformance.

Evidence: `tools/verify.py`, `tools/verification/`, and their focused self-tests.
Gap: complete new-game-to-ending coverage remains open.

### S017 — Structure

Rendering, interaction, navigation, story, asset, script, and world responsibilities have dedicated
modules, but `src/host/main.cpp` remains a 6,819-line legacy orchestration monolith. The normal
verifier is modular Python; three older shader/cleanup helpers remain shell-tool debt.

Evidence: `tools/check_structure.py` reports the ratcheted legacy limit and dedicated-module caps;
`tools/check_source_policy.py` names the exact three existing shell files and rejects additions.
Gap: extract the remaining mixed responsibilities without moving them into replacement god classes,
and migrate the three allowlisted shell helpers to cohesive Python owners.

### S018 — Mechanical quality gate

The structure check is automated and includes its own negative self-test. The repository does not
yet carry and enforce clang-format and clang-tidy configuration for all first-party C/C++ sources.
A focused dry-run on `src/engine/event_box.cpp` reports existing formatting drift, so adding a
nominal configuration without first repairing the corpus would not be a truthful quality gate.

Evidence: `tools/check_structure.py`, `tools/check_source_policy.py`, and `tools/ci.py`.
Gap: add the formatter/linter configurations, fix existing findings, and include them in the normal
verifier without suppressions.

### S019 — Configuration and logging

Most runtime diagnostics use Lucent and the executable establishes the project configuration prefix,
but host orchestration still reads `MANA_ASSETS` with `std::getenv`, queries display variables with
`SDL_getenv`, and prints an unknown-option error directly to `stderr`.

Evidence: `src/host/main.cpp`, the pinned Lucent dependency, and the no-growth debt ratchets in
`tools/check_source_policy.py`.
Gap: move environment and command-line policy behind a typed configuration owner and route every
diagnostic through the configurable logger.
