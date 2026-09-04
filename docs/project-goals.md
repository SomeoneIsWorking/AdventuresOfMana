# Project goals

## G001 — Native, source-preserving Adventures of Mana port

Deliver the original game's behavior as a maintainable native C++ application that consumes a
player's legally obtained Adventures of Mana files instead of distributing those files or executing
the original ARM library.

Success conditions:

- The complete authored game flow, scripts, world, combat, presentation, audio, input, and saves are
  playable with behavior checked against evidence from the shipping Android release.
- Original data and Lua scripts are consumed without committing copyrighted game files.
- Host-native replacements preserve the recovered contracts rather than substituting guessed
  behavior.

Constraints and non-goals:

- Do not ship the APK, MPK, extracted assets, or original shared library.
- Do not execute or dynamically translate the original ARM library.
- Selective binary analysis is evidence for the native implementation, not a player dependency.

Related state: S001, S002, S003, S004, S005, S006, S007, S008

## G002 — Modern native presentation and interaction

Present the game through a portable native renderer and host integration while keeping enhancements
separate from fidelity behavior.

Success conditions:

- Rendering, UI, audio, and input use cohesive host owners with deterministic verification seams.
- Controller, keyboard, and authored touch input are supported where the target platform requires
  them.
- User settings and saves use the host operating system's application-data location.

Constraints and non-goals:

- A diagnostic renderer or scripted play-through is not a shipping presentation path.
- Visual enhancements must not silently change simulation or authored content.

Related state: S004, S005, S006, S007, S008, S009, S015

## G003 — Supported desktop and Android delivery

Provide reproducible, asset-free builds and player-facing setup on Linux, macOS, Windows, and
Android arm64 where each platform has a real maintained product boundary.

Success conditions:

- CI builds the actual product on every supported host platform without game files or secrets.
- Linux, macOS arm64, Windows x64, and Android arm64 packages have no-terminal first-run game-file
  selection and preserve the previous valid selection after errors.
- Android consumes the shared `android-port` build/package mechanics and Lucent runtime mechanics;
  the title owns only its application identity, JNI composition, validation, touch policy, and UI.

Constraints and non-goals:

- A source-policy or synthetic dependency job does not count as a platform product build.
- CI and release packages never contain copyrighted game files.

Related state: S010, S011, S012, S013, S014

## G004 — Maintainable and falsifiable implementation

Keep code ownership explicit, replace the legacy host monolith with cohesive components, and make
verification capable of demonstrating both success and failure.

Success conditions:

- The normal verifier enforces formatting, linting, structure, tests, and portable configuration.
- Configuration flows through a typed owner and diagnostics flow through the project logger.
- Recurring automation is modular Python; `run.sh` remains only a thin launcher.

Constraints and non-goals:

- Do not weaken gates, duplicate behavior in tests, or raise structure limits to accommodate growth.

Related state: S016, S017, S018, S019
