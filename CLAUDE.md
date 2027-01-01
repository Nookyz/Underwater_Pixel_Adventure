# Underwater Pixel Adventure

Original 2D underwater point-and-click adventure for Windows PC. Gameplay inspired by Freddi Fish, look inspired by Dave the Diver. References only: never copy their characters, stories, art, UI or other content.

**Stack:** Godot 4.8, GDScript, 16:9, 60 FPS, mouse-first, high-resolution pixel art.

## Working with the user
- Work in small, independently testable increments. Never build the whole game in one step.
- Explain purpose and architecture before a major system. Ask before major architectural changes.
- Never modify, regenerate or replace existing artwork without approval.
- Every location and every character gets a prompt for its picture (`tools/locations/prompts/`, `tools/characters/prompts/`). Before writing one, always ask the user what they want to see there; never fill the gaps silently.
- The story is unfinished. Never invent facts; label them CONFIRMED / PROPOSED / UNDECIDED.
- When the user brings a new idea, check how it fits the design and architecture, and point out conflicts.
- Report incomplete work, blockers and unverified results. Never present placeholders as finished.
- Do not remove existing functionality silently. Keep the project runnable after each milestone.
- Do not commit unless asked. After a task, suggest a commit message.

## Design decisions
- **Display:** starts fullscreen, F11 toggles a window. Base 1920×1080, one art pixel is a 3×3 block (2×2 in locations from the library on), scaled to the screen (×1 on 1080p, ×1.33 on 1440p, ×2 on 4K).
- **Camera:** fixed during play; moves only in cutscenes. No parallax: background layers stay still.
- **Input:** left click = contextual action (talk / use / pick up), right click = look. No verb menu.
- **Movement:** no free swimming. The player swims only to an object it will use or when changing location; clicks on empty water do nothing.
- **Prototype visuals:** basic lighting, bubbles and a water shader belong in Phase 2, not Phase 5.
- **Save data:** progression state is serializable from Phase 2; save/load UI comes in Phase 3.
- **Simplicity:** build a system only when gameplay needs it. No unnecessary dependencies.

## Where to look
Open only what the task needs.

| Task | File |
|---|---|
| Mechanics, inventory, UI | `docs/GAME_DESIGN_DOCUMENT.md` |
| Systems, data flow, save state | `docs/ARCHITECTURE.md` |
| Story, characters | `docs/STORY_BIBLE.md` |
| List of places, their links and ideas (in Russian) | `docs/LOCATIONS.md` |
| Draft of the story, quests and mini-games (in Russian, not approved) | `docs/QUESTS.md` |
| Visual style, sprite specs | `docs/ART_BIBLE.md` |
| Picture of a new location (`/location`) | `.claude/skills/location/` |
| Current phase, next tasks, blockers | `docs/ROADMAP.md` |
| History | `docs/DEVELOPMENT_LOG.md` (latest entries only) |

Rules in `.claude/rules/` load when a matching file is read. Before creating the first file of a kind, read its rule: `architecture`, `gdscript-style`, `testing`, `assets-and-art`, `story-and-content`.

`docs/archive/` is the original brief. Do not read it unless the user asks or a requirement seems missing.

## Directories
- `assets/` art and audio; a location has one folder per object plus `background/`, shared animals are in `assets/creatures/`, bubbles and glow in `assets/effects/`; `assets/characters/pufferfish/` is the finished protagonist
- `scenes/`, `scripts/`, `resources/`, `shaders/`, `localization/`, `tests/`: create when first needed
- `tools/pufferfish/` Python generator for the protagonist's sprites
- `tools/characters/` generators for the other characters, with `prompts/` and `reference/` (the user's pictures)
- `tools/locations/` Python generators for location art (`canvas.py` drawing core, `reef_parts.py` reusable corals and rocks, one script per location)

## Commands
Godot is not in PATH; use the full path (Git Bash):

```bash
GODOT="D:/Godot_v4.8-stable/Godot_v4.8-stable_win64_console.exe"
"$GODOT" -e --path .                       # open the editor
"$GODOT" --path .                          # run the game (opens the menu)
"$GODOT" --path . scenes/path/to/scene.tscn   # run one scene
"$GODOT" --headless --path . --import         # import assets and surface errors
```

Art tools need pillow and numpy; use the project venv (`python -m venv .venv`, not in git):
- `.venv/Scripts/python tools/pufferfish/build.py` overwrites the protagonist's assets. Run it only with approval; `--no-depth` skips the slow `swim_away` and `swim_closer` sheets; naming animations (`build.py sleep`) draws only those. `look.py` draws only the overlay with the eyes, `talk.py` those with the mouth, `mood.py` those with the moods; rerun them after any change to idle or swim.
- `.venv/Scripts/python tools/locations/reef_reference.py [part ...]` cuts the reef background and brain coral out of the user's picture; `reef_animation.py [part ...]` draws its clam, chest, starfish, eel, shy fish and moving corals; `coral_reef.py [part ...]` draws small reef objects and shared animals. Both overwrite manual edits, so name only the parts that changed.
- `.venv/Scripts/python tools/locations/shipwreck_reference.py [part ...]` cuts the shipwreck out of the user's picture and draws its animations with `animation.py` (the octopus takes a minute); `shipwreck_key.py` draws the rope key.
- `.venv/Scripts/python tools/characters/ship_crab.py [animation ...] [parts]` cuts the ship's guard crab out of the user's picture (`tools/characters/reference/`) and draws its animations; without names, all of them (run the animations side by side to save time).
- `.venv/Scripts/python tools/characters/hero_mother.py [animation ...]` does the same for the hero's mother, `hermit_crab.py` for the hermit crab of the street (`move` is its change of home, `in_shell/<animation>` the new home, `props` the things around; the shell is in `crab_shell.py`), `betta_classmate.py` for the betta girl (`wear` puts on the pearl, `pearl` is its layer; all of it takes two minutes), `seahorse_classmate.py` for the seahorse and `angelfish_classmate.py` for the angelfish (one minute each; both use `cutout.py`), `mackerel_fry.py` for the six fry of the school (one color per folder, a few seconds), `turtle_teacher.py` for the teacher, `market_gatekeeper.py` for the gatekeeper with his bubble and `octopus_librarian.py` for the librarian in his armchair (half a minute each).
- `.venv/Scripts/python tools/locations/rock_cleft_reference.py [part ...]` cuts the cleft, its clam and lantern out of the user's picture.
- `.venv/Scripts/python tools/locations/town_square_reference.py [part ...]` cuts the town square out of the user's picture and draws its living objects; `home_reference.py` does the same for the hero's home, `street_reference.py` for the street and the far rays, `school_corridor_reference.py` for the school corridor, `classroom_reference.py` for the classroom, `library_reference.py` for the library, `ray_stop_reference.py` for the stop of the rays and `market_lane_reference.py` for the market lane (all three on the grid 960×540; run the parts side by side, a minute at most). `library_books.py` draws the lost books of the library and their cards.
- `.venv/Scripts/python tools/locations/to_grid.py picture.png name` brings a generated picture of any location to our pixel grid; add `960` for the finer grid.
- `tools/ui/map.py [part ...]` draws the map, its ink, the large bottle and the map icon; `tools/ui/menu.py` the menu font, title and buttons; `tools/locations/menu_reference.py [part ...]` the menu background and its fish. `tools/ui/build.py` rebuilds other UI and item icons, `tools/audio/build.py` the sounds.

## Finishing a task
1. Review the diff: complexity, duplication, naming, error handling.
2. Run relevant tests. For visual work, run the scene in graphical mode; reading code is not visual verification.
3. Update a doc only if a decision or behaviour it describes changed.
4. Tell the user what changed, how to launch it, what they should see and what is unverified. Wait for feedback when visual approval matters.
