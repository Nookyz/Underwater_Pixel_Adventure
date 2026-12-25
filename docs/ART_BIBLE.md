# Art Bible

Detailed, colorful, high-resolution pixel art. The existing pufferfish is approved and sets the standard for everything else.

## Protagonist
Reference: `assets/characters/pufferfish/concept/concept_sheet.png`

- Drawn in the game at 0.75 of the concept size (about 66×57 px), re-rendered, never scaled in the engine.
- Frame 128×128, pivot 64,64, faces right, safe to flip horizontally.
- Exact colors: `metadata/palette.json`. Timings: `metadata/animation_config.json`.
- Ready for Godot: `pufferfish_frames.tres`.

| Animation | Frames | Loop |
|---|---|---|
| idle | 6 | yes |
| swim | 8 | yes |
| turn | 4 | no |
| inflate | 6 | no, frame 3 can be held |
| interact | 6 | no, the touch is on frame 2 |

## Observed style
- Warm orange and cream body with teal eyes, contrasting with blue water.
- Dark outline, stepped shading, light from above, crisp pixels without blur.
- Large expressive eyes, readable silhouette.

## Working rules
- Base resolution 640×360. All art is drawn at 1:1 pixel density.
- Backgrounds stay cooler and lower in contrast than characters and interactive objects.
- Rooms use several background layers, light from above, bubbles, particles and small ambient animation.
- UI uses bubbles, soft highlights and the same pixel density.

## Coral reef (approved, the standard for other locations)
- Palettes: ramps in `tools/locations/reef_parts.py`, dark to light, 5–6 steps; water ramp in `coral_reef.py`.
- Depth: full color and dark outlines on the ground layer; middle layer mixed about 50% with the water color; far layer nearly all water color; dark blue foreground corners.
- Layers are 672×376 to leave room for parallax.
- Interactive objects sit on open sand, away from decoration, and brighten on hover.

## Still to define
NPC proportions, UI font, animation timing for NPCs and objects.
