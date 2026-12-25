# Art Bible

Detailed, colorful, high-resolution pixel art. The existing pufferfish is approved and sets the standard for everything else.

## Protagonist
Reference: `assets/characters/pufferfish/concept/concept_sheet.png`

- Drawn in the game at 2.25 of the concept size (about 198×171 px), re-rendered, never scaled in the engine.
- Frame 384×384, pivot 192,192, faces right, safe to flip horizontally.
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
- **3D pixel art everywhere**, matching the pufferfish: every object is built as a solid shape with depth and surface direction, lit by one sun from the upper left, throws shadows and is stepped into its color ramp. No flat drawings with a texture on top.
- Dark outline, stepped shading, light from above, crisp pixels without blur.
- Large expressive eyes, readable silhouette.

## Working rules
- Base resolution 1920×1080. All art is drawn at 1:1 pixel density.
- **Nothing floats.** Everything that grows or lies must touch its support, with a contact shadow and a crust or sand around the base. Place parts with `plant()` in `tools/locations/reef_parts.py`: it finds the support and stops the build if there is none.
- Backgrounds stay cooler and lower in contrast than characters and interactive objects.
- Rooms use several background layers, light from above, bubbles, particles and small ambient animation.
- UI uses bubbles, soft highlights and the same pixel density.

## Coral reef (approved, the standard for other locations)
- Palettes: ramps in `tools/locations/reef_parts.py`, dark to light, 5–6 steps, doubled when drawn; water ramp in `coral_reef.py`.
- Depth: full color and dark outlines on the ground layer; middle layer mixed about 50% with the water color; far layer nearly all water color; dark blue blurred foreground corners.
- Builders use units of 3 pixels (`K` in `canvas.py`). Layers are 2016×1128 px to leave room for parallax.
- Interactive objects sit on open sand, away from decoration, and brighten on hover.

## Still to define
NPC proportions, UI font, animation timing for NPCs and objects.
