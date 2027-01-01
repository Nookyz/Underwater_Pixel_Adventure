# Architecture

Status: accepted 2026-12-25; the user delegated architecture decisions to Claude. Built so far: display setup, Player, Room, Interactable, the coral reef, GameState, ItemData, InventoryUI, RoomLoader, the shipwreck, the main menu, Settings, SaveGame, the pause.

## Systems
| System | Responsibility | Form | Phase |
|---|---|---|---|
| GameState | All persistent state; the only thing that is saved | Autoload | 2 |
| Settings | Volume, fullscreen, language; own file `user://settings.cfg`, apart from the progress | Autoload | 2 |
| Main menu | First scene; opens the game scene `scenes/main/main.tscn` | Scene | 2 |
| RoomLoader | Loads rooms, transitions, entry points | Node in the main scene | 2 |
| Player | Movement and animation | Scene | 1–2 |
| Interaction | Clickable objects, contextual action | Component on Area2D | 2 |
| Inventory | Item rules on top of GameState, plus bubble UI | Script + UI scene | 2 |
| Dialogue | Plays `DialogueData`: lines in a bubble, up to three answers | UI scene | 2 |
| Puzzle | Local puzzle logic, result stored in GameState | Per-room scenes | 2 |
| ItemViewer | Shows one item large, blocks the room behind it | UI scene | 2 |
| Quest | Objectives driven by story flags | Script + Resources | 3 |
| Cutscene | Plays sequences, locks input | Scene base | 3 |
| SaveGame | Writes GameState to `user://progress.json` and reads it back | Static class | 2 |
| MenuPages | Pages of buttons with a way back, shared settings page; used by the main menu and the pause | UI scene | 2 |
| PauseMenu | Stops the tree, opens from the gear bubble or Esc; shows its own copy of the hero, asleep, while the one in the room is hidden | UI scene | 2 |
| Audio | Music and shared sounds | Autoload | 3 |

Phase 2 plays its few sounds with plain AudioStreamPlayer nodes. Ambient sounds of a room sit under its `Ambience` node on the `Ambience` bus, which `ScreenFade` (used by `RoomLoader` and the menu) fades together with the picture; `RandomSound` repeats a sound after random pauses. Localization uses Godot's built-in TranslationServer; interface texts are in `localization/ui.csv`, the look of buttons in `resources/ui/menu_theme.tres`. No separate Game, UI, Story Progression or Presentation managers: GameState flags cover story progression, and the others are added only if a real need appears.

## Data flow
```text
click → Interactable → action → Inventory / Dialogue / Puzzle
                                        ↓
                                    GameState ──signal──→ UI, room objects, quests
```

Rooms read GameState when they load, so a collected item stays gone.

## Rooms
- `Room` connects its `Interactables` children to the player: click → swim to the object's `Approach` marker → face it → interact animation → `interact()` on its touch frame. A new click before arrival replaces the target.
- An object extends `Interactable` and overrides `_interact()`. With `needs_approach` off it reacts at once and the player stays.
- `ItemSource` is the base for anything that gives an item once (`Openable` for the clam and the barrel, `Pickup`, `ShyFish`). `ReactingObject` covers scenery with sound, bubbles or an animation and needs no code; its sprite plays `react` on a click and `idle`, if there is one, the rest of the time; clicks during `react` are ignored. `SwingingBell` is a `ReactingObject` moved by a spring: it picks one of the drawn turns, so it can be pushed at any moment. `SchoolBell` is one that is silent until its clapper is used on it; then it takes other `SpriteFrames` and another sound and emits `rang`. `Openable` can show pictures of the lid on its way (`opening_textures`).
- `Sparkle` scene draws attention to items.
- `RoomExit` names a target scene and an entry marker there. On arrival the room emits `exit_used`; `RoomLoader` fades out, swaps the room and fades in, blocking clicks meanwhile. With a `required_flag` the way stays closed until GameState has that flag.
- `Entry` (or another named marker) and `Start` define the swim-in. The scale of an entry or `Approach` marker sets the player's size there. The player node is never scaled: `swim_away` and `swim_closer` hold a drawn frame for each of 48 sizes, and the distance left picks the frame.
- `destination_neared` starts the fade while the player is still swimming out.
- `Gatekeeper` blocks a way until paid with the item the player has chosen, also in parts: `<paid_flag>_1`, `_2` remember how many it has. It sets its flag and emits `items_paid` → Room → RoomLoader → Main → `InventoryUI.hand_over()`, which removes the items from GameState at once and plays the flight. `RequestBubble` shows wanted items as pictures.
- `PlayerEyes` lies over the idle animation and picks a drawn glance: the cursor, or a crossing `Swimmer` in the group `eye_catchers` once the cursor rests. `ReactingObject` can name a `startling_frame`; Room passes it to `Player.startle()`.
- `GlanceHint`, created by every Room, waits 20 seconds without clicks, then makes the player look at the next `ItemSource` that is not taken yet.
- `PlayerSleep` plays `doze` and `sleep` after 50 seconds without the mouse and `wake` on a click. It never holds a click back: a click on an object starts the swim at once.
- `CuriousFish` is an optional node of a Room: a school that gathers on `Player.fell_asleep` and scatters on `woke_up`. The positions of its children are their places around the hero.
- A click on the hero, Space (`puff_up`), or a scare makes it puff up. `Player.puffed_up` → Room → every node in the group `feels_puff` gets `feel_puff(center, radius)`: `BuriedItem` loses its sand if it is near, `Swimmer` darts, `WaveSway` bends the corals and plants of the picture (their places are listed in its material; everywhere they also sway a little without a wave: `always_on` and `idle_px`). Anything else that should react joins the group.
- `TouchArea` as a child makes a moving animal clickable and emits `touched`; the scene connects it to `Swimmer.dart()`, `Drifter.flash()` or a sound. Only the topmost object under the cursor gets a click. `HoppingObject` is a `ReactingObject` that hops.
- Remarks: `Interactable.text_id` and the ID of an item lead to the key `LOOK_<id>` in `localization/remarks.csv` (`Remarks`). A state such as `_EMPTY` or `_LOCKED` may have its own text, and texts ending in `_2`, `_3` take turns; without a text the hero is silent. Parts of the background picture are `Scenery` areas behind everything else in the room: they only answer a right click. Room and InventoryUI emit `remark_made` on a right click; Room also when `needs_comment()` says the player is stuck, and Main for the first item of a kind (flag `remarked.<item>`). `SpeechBubble` shows them; with every sound of the voice it emits `syllable_spoken`, which moves `PlayerMouth`, an overlay for idle and swim. `remark_made` carries the key, and `resources/ui/remark_moods.tres` lists which keys are said thoughtfully, in surprise or happily; `PlayerEyes` shows that mood until the bubble is gone.
- `Swimmer` moves its children across the room again and again with pauses: fish, schools and the whale. `Drifter` hovers in place: jellyfish.
- Draw order in the reef: background, whale, wall, ray shimmer, animals, front, plants, objects, plankton, player, vignette. The shipwreck and the cleft use the same order with one background and one front picture.

## Resources
- `ItemData`: ID, icon, `max_stack` (1 = unique, more = share one growing bubble) with a smaller `stack_icon`. States and combinations are added when first needed. File name = ID, in `resources/items/`.
- `DialogueData`: a talk of `DialoguePart`s, each with `DialogueLine`s and `DialogueChoice`s that name the next part. In `resources/dialogues/`, texts in `localization/dialogues.csv`. Conditions are added when first needed.
- `QuestData`: ID, objectives, completion flags.

## Talks
- `Talker` is an `ItemSource` with a character: it emits `talk_started` → Room → RoomLoader → Main → `Dialogue.start()`. The first talk is repeated until its item was given (it may not fit into the inventory); afterwards the later talk is played. A character that gives its item later remembers the finished first talk in its `met_flag`; so does one without any item, like the seahorse, a plain `Talker`. `Trader` is a `Talker` that takes an item, plays its `receive_animation` and then gives its own item. `HermitCrab` swaps its `SpriteFrames` for the new home; `BettaClassmate` shows the pearl as a layer over her sprite and always tells her news before a trade. `Teacher` picks one of five talks by the state of the bell and answers its `rang` signal (connected in the scene): once the break has calmed down he emits his own `clicked`, so the player comes to him as if they had clicked.
- The fry: `FryGame` knows the flags of the hide-and-seek. `HiddenFry` is an `Interactable` in its hiding place that needs no approach; `window` clips what is seen of it. The `FryShoal` of a scene holds those out in the open (`Fry`): with `places` they gather there, without them a found one swims out through `door`. `SchoolBreak` plays the start and the end in the corridor; `Eyelids` darken the room while they hide. `GuardAwakening` plays the scene with the fry and the `SleepingGuard` on the market lane. Whoever is not in a talk speaks through `Room.speech_made(key, speaker)`.
- Every line names a mood: the loops `<mood>_talk` while the letters appear and `<mood>` afterwards. All loops of a character move alike for 24 frames, so they can be swapped at any frame.
- A line with `gives_item` lets the character fetch the item from `item_place` and hand it over. Flag and item are set together at the end of that.
- `Dialogue` covers the screen, so nothing else can be clicked, and hears Space and M before the game does; Esc still pauses. It has its own `SpeechBubble` with `waits` on: a click completes the line, the next one goes on.

## Pickup flow
Object checks `GameState.can_add_item()` and sets its own "taken" flag → emits `item_given` → Room → Main → `InventoryUI.collect()` adds the item to GameState at once and plays the flight. State never waits for animation.

## Using items
- A click on a bubble takes the item in hand (`InventoryUI`, icon at the cursor). `held_item_changed` → Main → RoomLoader → `Room.held_item`; the next room gets it too.
- When the player touches an object, Room calls `interact(held_item)`. An object that accepts items overrides `_use_item()` and returns true; otherwise it reacts as usual. Afterwards `object_used` puts the item back. Nothing is ever taken from the inventory without the player choosing it.
- An object that wants another item emits `item_refused`; Room lets the hero shake its head (`Player.refuse()`). Objects that want no item stay silent.
- `Interactable._get_cursor_shape()` decides the cursor over an object. `RoomExit.direction` picks one of the arrows, which `GameCursor` puts on unused system shapes (`EXIT_SHAPES`).
- `item_suggested` from an object makes the inventory open and the item's bubble hop (`InventoryUI.suggest()`). It never chooses the item for the player.
- `LockedChest` is an `Openable` that needs a key. `Interactable.can_be_found()` keeps the glance hint away from things that cannot be reached yet.
- `CoveredPickup` lies behind a `ReactingObject` and can be taken only between two frames of its "react".
- `GameState.CAPACITY` is the limit, `InventoryUI.FEWEST_SLOTS` the shortest row; in between the row adds a `BubbleSlot` when the last free one is taken and drops spare ones when it closes.
- Every stack keeps its bubble while others leave. When a stack runs out, `BubbleSlot.burst()` pops the bubble and a new one grows there.

## Item views and the map
- `ItemData.view_scene` names an `ItemView` scene. A click on such an item: `InventoryUI.view_requested` → Main → `ItemViewer.open()`. The key M (`open_map`) goes the same way through `InventoryUI.view_item()`. A click outside, Esc or M closes it. A view that turns its item into another one calls `GameState.replace_item()` at once and emits `replaced` after its animation.
- `Room.id` is the stable ID of a location. `GameState.enter_room()` stores it as `current_room` and sets `visited.<id>`.
- A `BookPlace` in the library shows its card the same way: `card_shown` → `Room.view_requested` → RoomLoader → Main → `ItemViewer.open()`. The cards are `ItemData`, because one of them is to be carried later. Its `book` stays empty until that book is in the game.
- The map scene holds one `MapPlace` per location: drawing, ink stain, `Here` marker, `room_id`, and `hinted_by`, the room after which the place shows faintly through its ink. The ink melts at the first look after a visit and sets `map_cleared.<id>`. A new location needs two pictures from `tools/ui/map.py` and one more `MapPlace`, no code. A passage that is not drawn gets a `MapPassage` marker on the dashed line instead.

## State and saves
Main saves after every `GameState.changed` and shows `SaveBubble`; there is one save and no button for it. The menu loads it, "Continue" opens the saved room at its `Entry` marker. The folder and the scene of a room must be named like its ID. An unreadable file is kept as `progress.json.broken`. Tests set `SaveGame.path` to leave the real progress alone.

GameState holds only plain data keyed by stable IDs: story flags, items with their states, room, dialogue choices, viewed cutscenes. It has `to_dict()` / `from_dict()` and a version number from the first version.

## Inventory
State (which items, which state) is separate from presentation (bubbles). The UI redraws from signals and knows nothing about specific items. The bottle and the map are two ordinary items; opening replaces one with the other.

## Cutscenes
Each cutscene is a scene with an AnimationPlayer and a small shared script for input locking, skipping and the completion flag.

## Rendering
- Base resolution 1920×1080, fullscreen by default: ×1 on 1080p, ×1.33 on 1440p, ×2 on 4K.
- Viewport stretch, keep aspect, fractional scaling allowed for 1440p.
- Light is part baked (layers darker toward the sides, mist), part shaders: rays, caustics, vignette.
- Fixed camera; background layers stay still.

## Testing
Automated tests for state logic, headless loading checks for scenes, visual checks in the running game.

## Decisions
| Date | Decision |
|---|---|
| 2026-12-25 | Fixed camera, moves only in cutscenes |
| 2026-12-25 | Contextual left click, look on right click |
| 2026-12-25 | Fullscreen by default, 1920×1080 base (was 640×360, then 1280×720) for more detail |
| 2026-12-25 | No free swimming; the player moves only to objects and exits |
| 2026-12-25 | Serializable state from Phase 2 |
