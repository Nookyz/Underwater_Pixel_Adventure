# Development Log

Newest first. A few lines per entry: what changed, decisions, remaining issues.

## 2026-12-25: Godot project
- Created the Godot 4.8 project: fullscreen, 640×360 base, integer scaling, F11 toggle, main scene with the pufferfish idling.
- Windowed size is always a whole multiple of the base; otherwise the title bar pushed scaling down to 1×.

## 2026-12-25: Project setup
- Split the original brief into `CLAUDE.md`, path-specific rules and docs. Original kept in `docs/archive/`.
- Settled camera, click controls, early lighting and early serializable state.
- Initialized git.
- Remaining: name, languages and asset sources undecided.
