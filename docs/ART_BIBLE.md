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
- Base resolution 1920×1080. **One art pixel is a 3×3 block of screen pixels** (640×360 art pixels per screen, exactly 4×4 on 1440p); in locations from the library on it is a 2×2 block. Shaders and effects move in the same blocks. This includes the pufferfish.
- **Standard for generated pictures** (the user's decision): the balance of the cleft, with slightly more pixels. Detail between the cleft and the reef. Prompts for new locations ask for 960×540 art pixels (the user's decision, from the library on), and the library is shown in the game on that grid, 2×2 screen pixels per art pixel, finer than the hero and all earlier art (the user's decision). UNDECIDED: whether earlier places and the characters follow. `tools/locations/reference/style.png` is attached to every prompt; `tools/locations/to_grid.py` brings whatever a generator returns to this grid and measures the detail.
- **Nothing floats.** Everything that grows or lies must touch its support, with a contact shadow and a crust or sand around the base. Place parts with `plant()` in `tools/locations/reef_parts.py`: it finds the support and stops the build if there is none.
- Backgrounds stay cooler and lower in contrast than characters and interactive objects.
- Rooms use several background layers, light from above, bubbles, particles and small ambient animation.
- UI uses bubbles, soft highlights and the same pixel density.
- The map is warm parchment with sepia lines; places on it are small faded drawings, ink is dark blue-violet.
- **Water surface.** Wherever the surface is seen at the top of a location, it moves gently (`shaders/water_surface.gdshader`; the user's decision).

## Coral reef (the user's own picture)
- The background is the user's picture itself, reduced to our pixel grid: `tools/locations/reference/coral_reef.png`. `reef_reference.py` cuts it into `reef.png`, `front.png` (what animals swim behind), the brain coral and other live parts. `reef_animation.py` draws what moves: the closed clam and chest are the picture itself, two finger corals bend their painted arms, `reef_roots.py` adds the feet and ledges under the corals, the starfish, eel and shy fish are drawn.
- Mood: teal water, painted sun shafts, light sand, pink, violet and orange corals between dark rocks.
- Fish and jellyfish are cut from the twin picture with animals; the whale is a drawn silhouette, half transparent so it stays far away. All of them are in `assets/creatures/reef_animals.tres`.
- New objects for the reef take their colors from this picture.

## Main menu (the user's own picture)
- The background is the user's picture reduced to our grid (`tools/locations/reference/main_menu.png`), without its bubbles and fish, which move on their own.
- Font (PROPOSED): own pixel capitals, `assets/ui/menu/font.fnt`, drawn by `tools/ui/menu.py`. `font_small.fnt` is the same at half the size, for remarks and small texts.

## Cleft in the rocks (the user's own picture)
- The picture has its own pixels, 480×270, coarser than the reef. The user accepted it as it is; it is enlarged to our grid with clean edges, like the main menu. The open clam and the lit lantern are drawn after it.

## Shipwreck (the user's own picture)
- The picture was reduced to our grid by `to_grid.py`; `shipwreck_reference.py` cuts it into `ship.png` (moving things taken out, the holes filled from their surroundings) and `front.png` (the hull; animals outside show through its holes).
- Mood: turquoise light through the broken deck, warm wood, one amber lantern.
- The rope key is still an older, coarser drawing (`shipwreck_key.py`).
- The hero's mother comes from the user's picture: 97 art pixels long, the size the user chose (the hero has 70). Body and fins are cut out; eyes, glasses, brows and lips are drawn anew after the picture. Each animation has its own folder in `assets/characters/hero_mother/`.
- The hermit crab comes from the user's picture: 90 art pixels long without the antennae. Eyes, mouth and antennae are drawn anew, the white dots are larger and the label shows a wave. The clapper on the antenna can be left out (`hermit_crab.py`). The new shell is drawn by us as a real spiral (`crab_shell.py`), mother of pearl in mint with gold; it is a layer of its own and can be replaced by a picture.
- The betta girl comes from the user's picture: 109×90 art pixels with her fins (the user's choice). Eyes, mouth and the setting of the clip are drawn anew, the pearl is a layer of its own (`betta_classmate.py`). The picture looks to the left; the scene mirrors her.
- The gatekeeper, a parrotfish, comes from the user's picture: 123×83 art pixels on the fine grid of 2×2, like the lane he sleeps in. Eyes, the inside of the mouth and the bubble are drawn by us (`market_gatekeeper.py`).
- The six fry, little Spanish mackerels, come from one picture of the user: 47×22 art pixels on the grid of the hero, at half the detail of the picture. Only the color of back and fins differs: blue, turquoise, coral, pink, lilac, mint. Eyes, mouth, spots and outline are drawn by us (`mackerel_fry.py`).
- The teacher, a turtle, comes from the user's picture: 109×78 art pixels. Shell, skin, flippers, eyebrows and glasses are cut out and moved; the eyes, the inside of the mouth and the far lens are drawn anew (`turtle_teacher.py`).
- The seahorse comes from the user's picture: 46×83 art pixels. Head, scarf, fins, jaw and tail are cut out and moved, only eyes, eyebrows and the inside of the mouth are drawn anew (`seahorse_classmate.py`).
- The angelfish comes from the user's picture: 83×76 art pixels. The fins and the bow tie are cut out and moved, eyes, eyebrows and mouth are drawn anew (`angelfish_classmate.py`).
- The guard crab comes from the user's picture: parts are cut out and moved, eyes and mouth are drawn anew. Each animation has its own folder in `assets/characters/ship_crab/` with the sheet and a GIF to look at.

## Interactive objects (standard for all new ones, the user's decision)
- As detailed as the picture around them: cut from the picture, or drawn four times finer and reduced, with `tools/locations/animation.py`. The octopus in the barrel is the model.
- What is already in the picture is animated itself, not redrawn: its arms are cut out and bent one by one (the anemone).
- Animations run at 12 frames per second with a separate drawing for each change. A reaction has 20 to 80 frames: getting ready, the action with small overshoots, a pause, the way back.
- Creatures also have a looping `idle`: they blink, look around, peek out.
- Openings (lids, shells) get about 8 pictures between closed and open.
- The first and last frame of a reaction match the picture at rest, so nothing jumps.
- Something the player may push again while it moves (the bell) is drawn as a row of poses, and a script picks the pose.

## Still to define
NPC proportions, animation timing for NPCs.
