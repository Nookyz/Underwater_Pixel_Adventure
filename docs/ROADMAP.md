# Roadmap

**Now:** Phase 1. **Next:** M1.3.

## Phase 1: Foundation
| Milestone | Accepted when | Status |
|---|---|---|
| M1.1 Instructions, docs, git | Files split, repository initialized | Done |
| M1.2 Godot project | Opens without errors; pixels are crisp in window and fullscreen | Done, awaiting user's visual check |
| M1.3 Pufferfish in a test scene | Idle and swim play correctly; the user approves the look | Not started |

## Phase 2: First playable prototype
| Milestone | Accepted when |
|---|---|
| M2.1 Movement | Click to swim, with correct turning |
| M2.2 First location | Layers, light, bubbles and water shader; the user approves the look |
| M2.3 Interaction | Contextual click and look work on test objects |
| M2.4 Game state | State survives a `to_dict` / `from_dict` round trip in a test |
| M2.5 Bubble inventory | Items show in bubbles, no duplicates |
| M2.6 Bottle | Found, picked up with animation and sound, inspected, map discovered |
| M2.7 NPC and puzzle | One conversation and one simple puzzle, playable start to finish |

## Phase 3: Core systems
Item combinations, dialogue branching, quests, story progression, puzzle state, cutscenes, save/load, audio, settings.

## Phase 4: Content production
Repeatable workflows for locations, NPCs, objects, dialogue, quests, puzzles, cutscenes, story events and asset import.

## Phase 5: Polish
Refine animation, lighting, effects and UI; performance; full test of transitions, saves, inventory, puzzles, story and cutscenes; softlock hunt.

Phases 3–5 are split into milestones when they get close.

## Blockers and risks
- Missing assets: interact animation, first location, bottle, map, bubble UI, NPC, all audio.
- Source of new art is undecided; matching the pufferfish's quality is the main visual risk.
- Changing the base resolution after backgrounds are drawn means redrawing them.
