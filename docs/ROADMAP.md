# Roadmap

**Now:** playable from the reef through the ship and the cleft to the town square, the hero's home, the street, the school corridor, the classroom, the library, the ray stop and the market lane. The hero talks with Mum at home, with the hermit crab on the street and with the three classmates in the classroom and with the teacher in the school corridor; the chain pearl, shell, bell clapper, ringing bell, locker key works, and so do the hide-and-seek with the fry in the school and waking the gatekeeper with them. **Next:** the yellow locker, the rest of the librarian's quest (his talk, the cards and the first of three books work), the inhabitants of the ray stop, the reason for which the gatekeeper lets the hero into the city; after that the soup can be finished.

## Reef improvements, approved 2026-12-26
Each one is a branch of its own.

| Step | Status |
|---|---|
| Ambient sound: water, bubbles, whale song | Done |
| The hero looks around: eyes follow the cursor and the whale, it puffs up at the eel | Done |
| Small things answer a click: fish, jellyfish, shells, the second amphora, the whale | Done |
| Locked chest, temporary key in the shipwreck; items are chosen in the inventory and used by hand | Done; a pearl stands in for the undecided item |
| Bottle opens and shows the map, stained with ink that clears over visited places (step 1 below) | Done |
| Hint by glance: after a while without clicks the hero looks at something not found yet | Done |
| The hero falls asleep when left alone, a click wakes it | Done |
| Small fish gather around the sleeping hero and scatter when it wakes | Done |
| The eel trades a sea urchin for a find | Postponed by the user, may not be needed |
| Puffing up as an ability (click or Space); a heap of sand on the reef teaches it, corals and seaweed sway | Done |
| The hero shakes its head at an item that does not fit | Done |
| Arrow cursor over exits; vines on the reef that swing and sound | Done |
| Right click to look (step 2 below) | Done; texts wait for approval |

## To do, in proposed order
Each step is a branch of its own and can be tested alone.

| # | Step | Done when | Needs from the user |
|---|---|---|---|
| 1 | Inspect items | A click on an item in the inventory shows it large; the bottle opens and gives the map | Done |
| 2 | Remarks | Right click gives the hero's short remark; no names at the cursor, as the user wants | Done; texts wait for approval |
| 3 | Saving | Progress survives closing the game; continue and new game work | Done |
| 4 | Menus | Title screen, pause, sound volume, quit | Done, except the game title (a working one is shown) |
| 5 | Behind the crab: a short passage in the rocks to the town square; the hero's home comes after the square | The open passage leads there and back; the map shows the fish on the dashed line while in the passage | Done; the arch leads to the town square, and from there to the hero's home, which waits for the user's approval |
| 6 | First conversation: the hero's mother | She talks, gives the class photo and asks for three seasonings; the photo no longer hangs there to be picked up | Done, waits for the user's approval; texts are proposals |
| 7 | Trader | Pearls found after the crab can be exchanged for an item | What is for sale (the trader has a shop, a location of its own) |
| 8 | Music and ambience | Each location has its own calm loop and water sounds | Mood, or approval of samples |

Can be done at any time: automated tests in the repository (framework to be chosen), a test build for Windows outside the editor.

**The shipwreck is rebuilt from the user's picture**, and the reef's live objects are redrawn in the same detail. Its guard crab is rebuilt from the user's picture too.

## Decisions waiting for the user
- Whether the six newest places of `LOCATIONS.md` stay, and the open questions at the end of `QUESTS.md`.
- What lies in the reef chest; proposed: the broken part of the lighthouse.
- The large map: 29 drawn locations and 17 passages, see `LOCATIONS.md`. Rays carry the player to visited places. The map picture has to be laid out for that many places.
- The final name of the missing boxfish: the talks wait for it. His picture is chosen and used for the portrait on the square and the class photo; his six poses are not drawn yet.
- Game languages (English and Russian are in the menu for now), the title and the hero's final name.

## Phase 1: Foundation
| Milestone | Accepted when | Status |
|---|---|---|
| M1.1 Instructions, docs, git | Files split, repository initialized | Done |
| M1.2 Godot project | Opens without errors; pixels are crisp in window and fullscreen | Done |
| M1.3 Pufferfish in a test scene | Idle and swim play correctly; the user approves the look | Done |

## Phase 2: First playable prototype
| Milestone | Accepted when | Status |
|---|---|---|
| M2.1 Movement | Swims to objects and on entry, with correct turning; no free swimming | Done |
| M2.2 First location | Layers, light, bubbles and water shader; the user approves the look | Done |
| M2.3 Interaction | Contextual click and look work on test objects | Done |
| M2.4 Game state | State survives a `to_dict` / `from_dict` round trip in a test | Done; test is not in the repository until a framework is chosen |
| M2.5 Bubble inventory | Items show in bubbles, no duplicates | Pickup, open and close work; inspecting works for the bottle and the map; remarks work |
| M2.6 Bottle | Found, picked up with animation and sound, inspected, map discovered | Done |
| M2.7 NPC and puzzle | One conversation and one simple puzzle, playable start to finish | The crab puzzle works without words; a conversation remains |
| M2.8 Second location | Swimming there and back without jerks; the user approves the look | Done |

## Phase 3: Core systems
Item combinations, dialogue branching, quests, story progression, puzzle state, cutscenes, save/load, audio, settings.

## Phase 4: Content production
Repeatable workflows for locations, NPCs, objects, dialogue, quests, puzzles, cutscenes, story events and asset import.

## Phase 5: Polish
Refine animation, lighting, effects and UI; performance; full test of transitions, saves, inventory, puzzles, story and cutscenes; softlock hunt.

Phases 3–5 are split into milestones when they get close.

## Blockers and risks
- Missing assets: music.
- The pixel font has capitals only, Latin and Russian. Ukrainian letters and lowercase are missing.
- Changing the base resolution after backgrounds are drawn means redrawing them.
