# Project architecture rules

Applied renderer ownership: `gpu_runtime_renderer` owns the shipping SDL3 GPU
device and optional presentation; `gpu_frame_renderer` composes immutable scene,
UI, and fade inputs; `gpu_presentation` owns the window/swapchain. GLES is not a
game backend and remains only in the explicit single-model inspection path.

- `src/host/main.cpp` is legacy orchestration debt. Do not add a subsystem, gameplay rule, parser,
  diagnostic implementation, or route table to it. Extract the touched responsibility behind a
  narrow interface first, and ratchet its permitted size downward in the same change.
- Engine behavior belongs under `src/engine/`; desktop orchestration and verification drivers belong
  under `src/host/`; binary/archive formats belong under `src/mcf/` or `tools/asset/`.
- `tools/check_structure.py` is part of the normal verification gate. Do not raise a legacy baseline
  to accommodate new code. A change that reduces a baseline must lower the recorded limit.
