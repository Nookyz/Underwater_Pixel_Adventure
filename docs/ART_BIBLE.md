# Art Bible

Detailed, colorful, high-resolution pixel art. The existing pufferfish is approved and sets the standard for everything else.

## Protagonist
Reference: `assets/characters/pufferfish/concept/concept_sheet.png`

- Re-rendered at 0.75 of the concept size and saved ×3, so its pixels match the world (about 200×175 screen px). Never scaled in the engine.
- Frame 384×384, pivot 192,192, faces right, safe to flip horizontally.
- Exact colors: `metadata/palette.json`. Timings: `metadata/animation_config.json`.
- Ready for Godot: `pufferfish_frames.tres`.

| Animation | Frames | Loop |
|---|---|---|
| idle | 6 | yes |
| swim | 8 | yes |
| turn | 4 | no |
| inflate | 6 | no, frame 3 can be held |
| refuse | 9 | no, follows the touch of interact |
| interact | 6 | no, the touch is on frame 2 |
| swim_away | 48 | no, seen from behind, full size down to 1/3; frame follows the distance |
| swim_closer | 48 | the same facing the viewer, played backwards while approaching |

`idle_look.png` is an overlay for idle: the eyes in 8 directions (rows) for its 6 frames (columns), made by `tools/pufferfish/look.py`. `idle_talk.png` and `swim_talk.png` do the same for the half open and the open mouth (`talk.py`). `idle_mood.png` and `swim_mood.png` hold thoughtful, surprised and happy eyes (`mood.py`). The approved frames are unchanged.

## Observed style
- Warm orange and cream body with teal eyes, contrasting with blue water.
- **3D pixel art everywhere**, matching the pufferfish: every object is built as a solid shape with depth and surface direction, lit by daylight and by glowing creatures, throws shadows and is stepped into its color ramp. No flat drawings with a texture on top.
- Dark outline, stepped shading, light from above, crisp pixels without blur.
- Large expressive eyes, readable silhouette.

## Working rules
- Base resolution 1920×1080. **One art pixel is a 3×3 block of screen pixels** (640×360 art pixels per screen, exactly 4×4 on 1440p). Shaders and effects move in the same blocks. This includes the pufferfish.
- **Nothing floats.** Everything that grows or lies must touch its support, with a contact shadow and a crust or sand around the base. Place parts with `plant()` in `tools/locations/reef_parts.py`: it finds the support and stops the build if there is none.
- Backgrounds stay cooler and lower in contrast than characters and interactive objects.
- Rooms use several background layers, light from above, bubbles, particles and small ambient animation.
- UI uses bubbles, soft highlights and the same pixel density.
- The map is warm parchment with sepia lines; places on it are small faded drawings, ink is dark blue-violet.

## Coral reef (the user's own picture)
- The background is the user's picture itself, reduced to our pixel grid: `tools/locations/reference/coral_reef.png`. `reef_reference.py` cuts it into `reef.png`, `front.png` (what animals swim behind) and the live clam and brain coral.
- Mood: teal water, painted sun shafts, light sand, pink, violet and orange corals between dark rocks.
- Fish and jellyfish are cut from the twin picture with animals; the whale is a drawn silhouette, half transparent so it stays far away. All of them are in `assets/creatures/reef_animals.tres`.
- New objects for the reef take their colors from this picture.

## Main menu (the user's own picture)
- The background is the user's picture reduced to our grid (`tools/locations/reference/main_menu.png`), without its bubbles and fish, which move on their own.
- Font (PROPOSED): own pixel capitals, `assets/ui/menu/font.fnt`, drawn by `tools/ui/menu.py`. `font_small.fnt` is the same at half the size, for remarks and small texts.

## Cleft in the rocks (the user's own picture)
- The picture has its own pixels, 480×270, coarser than the reef. The user accepted it as it is; it is enlarged to our grid with clean edges, like the main menu. The open clam and the lit lantern are drawn after it.

## Shipwreck (dark look)
- Mood: mostly navy and indigo, one bright turquoise opening; light and saturated color mark what matters.
- Palettes: ramps in `tools/locations/reef_parts.py`, dark to light, 6 steps; water ramp in `coral_reef.py`.
- Depth: full color and dark outlines on the ground layer; middle layer slightly blue; far walls dissolve into the turquoise; almost black foreground rim.
- Builders count in art pixels and save files three times larger (`SCALE` in `canvas.py`). Layers are 2016×1128 px, placed at −48,−24; the margin is never seen.
- Interactive objects sit on open sand, away from decoration, and brighten on hover.

## Still to define
NPC proportions, animation timing for NPCs and objects.
