# Roadmap

**Now:** user reviews reef details, the bottle and the cursor. **Next:** second location with a transition, then inspecting the bottle and map.

## Phase 1: Foundation
| Milestone | Accepted when | Status |
|---|---|---|
| M1.1 Instructions, docs, git | Files split, repository initialized | Done |
| M1.2 Godot project | Opens without errors; pixels are crisp in window and fullscreen | Done, awaiting user's visual check |
| M1.3 Pufferfish in a test scene | Idle and swim play correctly; the user approves the look | Done in the main scene, awaiting user's visual check |

## Phase 2: First playable prototype
| Milestone | Accepted when | Status |
|---|---|---|
| M2.1 Movement | Swims to objects and on entry, with correct turning; no free swimming | Done |
| M2.2 First location | Layers, light, bubbles and water shader; the user approves the look | Done |
| M2.3 Interaction | Contextual click and look work on test objects | Left click and hover work on the clam; object names, right-click look and exits remain |
| M2.4 Game state | State survives a `to_dict` / `from_dict` round trip in a test | Done; test is not in the repository until a framework is chosen |
| M2.5 Bubble inventory | Items show in bubbles, no duplicates | Pickup, open and close work; selecting, names and inspecting remain |
| M2.6 Bottle | Found, picked up with animation and sound, inspected, map discovered | Found and picked up; inspecting it and the map remain |
| M2.7 NPC and puzzle | One conversation and one simple puzzle, playable start to finish | Not started |

## Phase 3: Core systems
Item combinations, dialogue branching, quests, story progression, puzzle state, cutscenes, save/load, audio, settings.

## Phase 4: Content production
Repeatable workflows for locations, NPCs, objects, dialogue, quests, puzzles, cutscenes, story events and asset import.

## Phase 5: Polish
Refine animation, lighting, effects and UI; performance; full test of transitions, saves, inventory, puzzles, story and cutscenes; softlock hunt.

Phases 3–5 are split into milestones when they get close.

## Blockers and risks
- Missing assets: map, NPC, music.
- Object names need a pixel font with Cyrillic, and the game languages are undecided.
- Changing the base resolution after backgrounds are drawn means redrawing them.
