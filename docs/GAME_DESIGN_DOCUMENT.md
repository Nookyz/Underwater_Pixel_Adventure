# Game Design Document

## Overview
Adventure, exploration, puzzle and mystery in an original underwater world. The player controls a pufferfish with the mouse.

**Core loop:** explore a location → inspect and talk → collect items → use or combine them to solve puzzles → unlock story and new locations.

## Controls
| Input | Action |
|---|---|
| Left click on open water | Nothing: there is no free swimming |
| Left click on an object or NPC | Swim to it, then contextual action: talk, use or pick up |
| Left click on an exit | Swim out to the next location |
| Right click | Look |
| Hover | Highlight and name |

The cursor is a pointed spiral shell. Over anything clickable it turns gold with a sparkle. Every click releases a few small bubbles.

## Interaction
Objects offer Look, Talk, Use and Pick Up. Each object defines in data which it supports and which is its default. The character swims to the object before acting and returns to its usual place after taking an item. Playful scenery reacts at once and does not move the character.

## Air bubble inventory
A signature feature: each item floats inside its own bubble. Original art and UI only.

**Look:** round transparent bubbles, soft highlights and reflections, subtle floating, smooth hover effect, item icon inside.

**Behaviour**
- Open and close; select; hover for name; inspect.
- Use an item on an object in the world; combine two items.
- Items can be removed, or change state after story events.
- Configurable capacity. No duplicate pickups unless the item allows it.

**Pickup sequence:** pickup animation → item flies to the inventory → lands in a free bubble → state updates → item is usable. Includes sound.

**Item data:** unique ID, name, description, icon, states, combinations.

**Layout:** a shell button in the top left corner opens a row of 6 bubbles beside it, over open water, so it never covers objects. The row opens by itself on a pickup and then closes, unless the player opened it.

### Tutorial item: pearl
The clam on the coral reef teaches interaction without text: it hops and releases bubbles every few seconds until clicked → opens and shows a sparkling pearl → a second click sends the pearl flying into a bubble. Pearls are exchanged with a trader in a later location.

All pearls share one bubble. It grows with each pearl, and the pearls float inside it slightly smaller. No number is shown. One bubble holds up to 10.

### First story item: bottle with a treasure map
Found in the first location, half buried in sand and sparkling. It can be inspected, picked up, inspected again in the inventory, and used to discover the map. Example states, not final: unopened, opened, map removed, map discovered.

## Dialogue
NPC conversations with subtitles. Branching and remembered choices arrive in Phase 3.

## Quests and puzzles
Quests have objectives and tracked state. Puzzles are environmental and use items or objects. Neither may lead to a dead end.

## Cutscenes
Reusable sequences can combine: character animation and movement, dialogue and subtitles, camera movement and transitions, scene transitions, sound and music, object animation, timed events, gameplay events, input lock and release. Build only what a real cutscene needs.

## Locations and NPCs
Rooms are connected and can be locked or unlocked. The player swims in from an edge on entry.

**Coral reef** (first location): bright shallow reef with a wooden shipwreck in the distance.

| Object | Reaction |
|---|---|
| Clam | Opens, gives a pearl, then only opens and closes |
| Teal coral | A shy fish peeks out and gives a pearl the first time; until then it shows itself with the pearl every few seconds |
| Bottle | Half buried and sparkling; picked up into its own bubble |
| Yellow sponge | Puffs bubbles |
| Starfish | Wakes up and waves |

No NPC is designed yet.

## Progression and saves
Tracked and saved: discovered objects, collected items and their states, completed quests, unlocked locations, dialogue choices, solved puzzles, story events, viewed cutscenes.

## Settings and accessibility
Fullscreen and configurable window, volume, subtitles, language. Further accessibility options: undecided.

## Open questions
- Target audience and approximate length.
- Game languages.
- Source of backgrounds, NPCs, items, sound and music.
