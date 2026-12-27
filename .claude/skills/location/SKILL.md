---
name: location
description: Create the picture of a new game location from the master prompt, or carry on once the user brings the finished picture. Use when the user types /location or asks to generate, draw or make a prompt for a location (сгенерируй локацию, нарисуй локацию, промпт для локации).
argument-hint: "<place from docs/LOCATIONS.md> [wishes] [| draw]"
---

# Location generator

Request: $ARGUMENTS

The master prompt is `prompt.md` in this folder. The user talks Russian; the prompt stays in English.

## 1. Fill in the configuration
1. Without a place in the request, list the places in `docs/LOCATIONS.md` that are not made yet and ask which one.
2. Read the place's row and links in `docs/LOCATIONS.md`, its facts in `docs/STORY_BIBLE.md`, and `docs/ART_BIBLE.md`. The user's words in the request come first, then ТВОЁ, ПРИНЯТО and CONFIRMED.
3. Ask the user what they want in the picture before writing the prompt, also for a place that already exists: mood and light, landmark, objects to keep, add or drop, composition and exits. Offer two to four fitting answers for each question and skip what the user has already said.
4. Fill every `{{FIELD}}` in `prompt.md` from the answers. List any small gap you filled yourself as your proposal. Never record such choices as facts.
5. Exits: one for each link in the scheme of `docs/LOCATIONS.md`. Every exit is visible and reachable.
6. A passage gets one screen, one joke or find, and few objects. A place on the map gets one landmark and three to six usable objects.
7. Delete the reference section that does not apply. No `{{` may remain.

## 2. Make the picture
- **An image generation tool is available in the session:** use it with the filled prompt and `tools/locations/reference/style.png` as the style reference. Sending the picture to an outside service needs the user's consent.
- **No such tool (the usual case):** you cannot make this picture yourself; say so. Save the filled prompt to `tools/locations/prompts/<name>.md`, show it in one copyable block, and tell the user to attach `tools/locations/reference/style.png` as the style reference and bring the result back.
- **The request says `draw` or "нарисуй сам":** draw it in Python, as in `coral_reef.py`, with the filled configuration as the brief. Reuse `canvas.py` and `reef_parts.py`. Tell the user beforehand that the result is simpler than a generated picture.

Give the twin prompt (end of `prompt.md`) only after the user has chosen the main picture.

## 3. Check the picture the user brings
Run `.venv/Scripts/python tools/locations/to_grid.py <picture> <name>_check` first: it measures the pixels and the detail and writes the picture on our grid. Look at that result, delete the check file when it is not chosen, and report briefly what passes and what fails:
- horizontal 16:9, at least 1920×1080 (check the file itself);
- the verdict of `to_grid.py`: a coarser grid than the 960 of the prompt or a painting without a grid can still be used if the converted picture looks good;
- one pixel size everywhere, no blur, no text or watermark;
- no hero, no animals, no bubbles in the main picture;
- every usable object is whole, apart from its neighbours and standing on something;
- open water for the hero to swim in, and all exits visible;
- style and light sit well beside the reef;
- nothing recognisable from another game.

If something fails, give a short correction prompt, not the whole one again. Wait for the user's approval of the picture before the next step.

## 4. Bring it into the game
Only when the user asks for it, on a branch of its own:
1. `tools/locations/to_grid.py <picture> <name>` writes `tools/locations/reference/<name>.png`, 640×360; with `960` as the last word 960×540, the grid of all places from the library on. Show the result. The layers need a margin that is never seen, 24 pixels left and right and 12 above and below at 960×540: see `layer()` in `library_reference.py`.
2. Cut the background, front layer and live objects in `tools/locations/<name>_reference.py`, following `library_reference.py` (`SCALE = 2`; the sway shader needs `block = 2.0`). Every interactive object meets the standard in `docs/ART_BIBLE.md`, "Interactive objects": detailed, many frames, creatures with an idle loop; use `animation.py`. Look at the sheets before building the scene.
3. Render to `assets/locations/<name>/`, then build the scene by the project rules.
4. Where the picture shows the water surface, make it move: a `WaterSurface` node with `shaders/water_surface.gdshader` right above the background, as on the reef.
