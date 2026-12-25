---
paths:
  - "scripts/**/*.gd"
  - "scenes/**/*.tscn"
  - "project.godot"
  - "docs/ARCHITECTURE.md"
---

# Architecture rules

- One clear responsibility per system. No god objects, monolithic managers or circular dependencies.
- Signals go up and across, direct calls go down to children.
- Content (items, dialogue, quests, cutscenes) lives in Resources, not in code. Adding content must not require editing core systems.
- Never hardcode individual interactions in the player controller or individual items in the inventory UI.
- Autoloads only for state or services that must outlive a room. Avoid other global state.
- Prefer composition over inheritance.
- Add an abstraction when a second real use appears, not before. Do not optimize without a measured problem.
- Every persistent object, item, quest and event has a unique, stable string ID. Renaming one breaks saves.
- Handle missing resources and invalid states gracefully, with a clear error.
- Pick the simplest Godot feature that works: Area2D for clickable objects, AnimatedSprite2D for sprite frames, AnimationPlayer for timed sequences, CanvasModulate + PointLight2D for light, GPUParticles2D for bubbles, shaders for water.
