# Development Log

Newest first. A few lines per entry: what changed, decisions, remaining issues.

## 2027-01-01: A growing inventory
- On the user's wish the number of bubbles is no longer fixed at 6: the row starts with 3, keeps one free and grows up to 12. The final limit is open. Old saves work unchanged. A long row covers more of the top of the screen.

## 2027-01-01: The first lost book
- The librarian talks (`Librarian` is a `Talker` now): the first ring of the bell brings the hero to him. Three cards with traces stand in the empty places (`BookPlace`), Great Expeditions stands behind the ladder (`CoveredPickup`) and can be put back. Art: `library_books.py`.
- The user kept the three books and chose which one hides behind the ladder. Open: which book lies in the yellow locker. Texts, traces and art are proposals. Waits for the user's approval.
- The font has no «», so texts go without them.

## 2027-01-01: The librarian
- The old octopus from the user's picture sits in the library (`octopus_librarian.py`, fine grid). Animations: `idle` (reads, turns a page), `bell` (once: startled), and the moods `calm`, `explain`, `thoughtful`, `surprised`, `happy`, `sad`, each with `_talk`. Size approved.
- On the user's approval his armchair replaced the empty one; the old one is gone from the background, and its assets were deleted.
- `Librarian` looks up when the bell on the desk rings (`ReactingObject.reacted`). Missing: his talk and the quest about the books. Waits for the user's approval.
- On the user's wish he sits lower, the frame of the library door is redrawn, and the shelves behind the rolling ladder have whole books and boards (`behind_ladder` in `library_reference.py`). The rolling animation itself is unchanged.

## 2027-01-01: Hide-and-seek
- The first ring starts a break: the fry rush out and announce the game; the hero counts to five with closed eyes, the screen is dark, and they hide in three rooms (`SchoolBreak`, `Eyelids`, `HiddenFry`). The found ones wait in the corridor and wake the teacher at the end.
- On the user's wish they no longer follow the hero. They wait on the market lane and wake the gatekeeper there once his bubble has burst (`GuardAwakening`). He got the animations `wake`, `awake` and `awake_talk`; the old ones are unchanged.
- The teacher calls the hero for the key only after the fry have hidden. Other characters can now speak in passing (`Room.speech_made`).
- Hiding places, texts and three new sounds are proposals. Missing: the reason to let the hero into the city. Waits for the user's approval.

## 2027-01-01: The fry
- Six little mackerels from the user's picture in six colors (`mackerel_fry.py`), size and colors approved. Animations: `idle`, `swim`, `giggle` (in hiding), `found` (once: startled, then a somersault), `shout` (the counting rhyme).

## 2027-01-01: The school bell rings
- The clapper is used on the bell in the school corridor and stays there (`SchoolBell`). The bell with a clapper is a second sheet, `bell_ringing`; the clapper is the one from the user's picture, the silent bell is unchanged. New sounds `school_bell`, `clapper_set`.
- The teacher (`Teacher`) has three more talks: the hero carries the clapper, after the first ring, during the break. After the ring he calls the hero and gives the key to the yellow locker (new icon). In the draft of the quests the game of the fry comes before the key; until it exists the key follows the ring at once.
- Texts, icon and sounds are proposals. Missing: the yellow locker (the key has no use yet), the fry with their game. Waits for the user's approval.

## 2027-01-01: The gatekeeper
- The parrotfish from the user's picture sleeps in the archway of the market lane (`market_gatekeeper.py`, `SleepingGuard`). His bubble breathes with his snoring and wobbles at a click. When the hero puffs up near it, it bursts; he starts up, looks around, falls asleep and blows a new one.
- He and his bubble are on the fine grid of 2×2 pixels, like the lane: on the grid of the hero his scales turned into noise.
- Three new sounds. Remarks, size and timing are proposals. Missing: waking him with the fry, his talk, the card, the market behind him. Waits for the user's approval.

## 2027-01-01: The teacher
- The old turtle from the user's picture floats in the school corridor (`turtle_teacher.py`): a waiting loop, in which he nods off and starts up, and five moods, silent and speaking. The user moved him from the classroom to the corridor.
- He has two short talks: he waits for the bell to ring and sends the hero to the street for the clapper. Texts, size and place are proposals. The usual place of the hero in the corridor moved to the left.
- Missing: fitting the clapper, the ringing bell, the fry with their game, the key to the yellow locker. Waits for the user's approval.

## 2027-01-01: The boxfish on the notice and the class photo
- The user chose the look of the missing boxfish as it is (`tools/characters/reference/missing_boxfish.webp`). His portrait replaces the question mark on the notice of the square; it is drawn anew pixel by pixel, because the picture is not readable at 20 pixels.
- The class photo at home shows all five pupils instead of silhouettes, its icon the hero and the boxfish.
- Remaining: his six poses, his name in the texts. The photo waits for the user's approval.

## 2026-12-30: The market lane
- The second of the user's two pictures is in the game behind the right gate of the ray stop (`market_lane_reference.py`), on the grid of 960×540.
- The user decided: the sleeping gatekeeper stands here, his bubble fills the archway to the market, the shop is open from the start, the game with the three shells stays in the casino.
- Three signs, the toy window, the fruit cart and the garland react, with six new sounds. What they do and all remarks are proposals.
- Missing: the gatekeeper (he needs the user's picture), the shop and the market. The map has no drawing for the lane yet. Waits for the user's approval.

## 2026-12-30: The stop of the rays
- The second of the user's two pictures is in the game behind the street (`ray_stop_reference.py`), on the grid of 960×540. The user marked the right gate as the way to the market lane and kept six stones instead of five.
- Bell, suitcases, timetable, bubble machine, stones and lamp react, with four new sounds; flag, water and rays move. What they do and all remarks are proposals.
- `water_surface` and `ray_shimmer` take the size of the art pixel as a parameter, `water_surface` also knows golden water.
- Missing: manta, young ray and sea cucumber (they need the user's pictures), the quest, the market lane, the way to the wild places. On the map the fish only stands beside the town: the stop has no drawing yet. Waits for the user's approval.

## 2026-12-30: The angelfish
- The know-it-all angelfish from the user's picture floats above the empty desk (`angelfish_classmate.py`), with a waiting loop, five moods and two short talks. The three classmates are complete. What the scripts of seahorse and angelfish share is in `cutout.py`.
- Texts, size and place are proposals. Waits for the user's approval.

## 2026-12-29: The seahorse
- The shy seahorse from the user's picture floats in the classroom (`seahorse_classmate.py`): a waiting loop and five moods, silent and speaking. It was made from the single picture, without a sheet of poses.
- It has two short talks around the line about the storm from `QUESTS_BEGINNING.md`. `Talker` now allows characters without an item. Texts, size and place are proposals. Waits for the user's approval.

## 2026-12-29: The spine of the story
- The user accepted: the missing one is a boxfish and friend of the hero, a storm carried him off, there is no villain, his letter never arrived, the grandfather kept the lighthouse. `QUESTS.md` is rebuilt around it (20 main and 9 side quests); the details are proposals. Texts and pictures in the game are unchanged.
- The user decided the look and character of the boxfish and that the hero kept putting him off. The prompt for his picture is ready.
- The first part is written step by step in `QUESTS_BEGINNING.md`. The user decided: the ship has no character but the guard crab, the hero returns to the reef only for the chest, the pepper is in the hermit crab's can, Mum gives a cookbook, the bookmark is the key. The talks in the game still name the ship; the list of texts to change is at the end of that file.

## 2026-12-28: The library
- The user's picture is in the game behind the right door of the corridor (`library_reference.py`). It is the first place on a grid of 960×540, as the user decided; hero and other places stay at 640×360. The globe keeps its real map with the user's consent.
- After the first look the user wanted the water in the window as bright as in the other school windows, the open door leaf gone (it opens into the corridor) and the real wall of the corridor in the doorway: window, scarves, bags and bench.
- Fourteen things are alive, with eight new sounds. What they do and all remarks are proposals.
- The librarian, his quest and the key to the cabinet are missing: he needs the user's picture (the prompt is ready). At 1440p the 2×2 pixels are scaled by 1.33 and come out uneven. Waits for the user's approval.

## 2026-12-27: The betta girl
- The red betta girl from the user's picture floats in the classroom (`betta_classmate.py`): a waiting loop, five moods, silent and speaking, and `wear`, in which she puts on the pearl. The user chose the size, the pearl in the clip and the news of the missing pupil before the trade. All texts are proposals.
- The trade of the hermit crab became a class of its own, `Trader`, used by both. `ShellForTesting` is gone from the street; an old save that already has its shell can get a second one, which does no harm.
- The answers of the player cover her lower fins and the shell while one picks. Waits for the user's approval.

## 2026-12-27: The classroom
- The user's picture is in the game behind the middle door of the corridor (`classroom_reference.py`). At the user's wish the lockers seen through the door and the hand bell are gone; the skull stays as it is.
- Chart, books, skull, drawers, chalk skeleton, three jars, seashell and notebook are alive, with six new sounds. What the objects do, the crosses in the notebook, the empty desk and all remarks are proposals.
- The turtle teacher and the three classmates are missing: they need the user's pictures (prompts are ready). Waits for the user's approval.

## 2026-12-27: The school corridor
- The user put a corridor between the street, the classroom and the library, so the school is no longer entered directly. The second of two pictures is in the game (`school_corridor_reference.py`); the bell is smaller than in the picture and has no clapper, as the user asked.
- Bell, five lockers, four drawings, trophies, scarves, bags, ball and crayon are alive, with ten new sounds. What the objects do and all remarks are proposals.
- Classroom and library only bring remarks. The clapper cannot be fitted yet and the classmate is missing: she needs the user's wishes and a picture. Waits for the user's approval.

## 2026-12-27: The hermit crab
- The violet hermit crab from the user's picture lives in the yard of the street (`hermit_crab.py`): a waiting loop and four moods, silent and speaking. It boasts, is ashamed of its can and asks for a shell. All texts are proposals.
- The exchange works: shell against clapper, with the crab moving house in one long animation. The shell is drawn by us (`crab_shell.py`).
- The user decided that a classmate at school trades the shell for one pearl; before, it was to lie at the ray stop. Until the school exists it lies in the street for testing (`ShellForTesting`, flag `street.test_shell_taken`). The clapper has no use yet. Waits for the user's approval.

## 2026-12-27: The street
- The user's picture is in the game as it is, as a passage behind the square (`street_reference.py`). Laundry, shell lamps, letter box, window, signpost and seaweed flag are alive; three manta rays, drawn by us, glide past far away. What the objects do and all remarks are proposals.
- Any `ReactingObject` in the group `feels_puff` now also reacts to the hero's puff.
- The ways to the school and the ray stop only bring remarks. Waits for the user's approval.

## 2026-12-27: Mum and the first conversation
- Mum is cut out of the user's picture (`hero_mother.py`) and has a waiting loop and four moods, silent and speaking. The user chose the larger size and phrases with two or three answers.
- Talks are data (`DialogueData`), played by one `Dialogue` screen. She gives the class photo, which can no longer be taken from the wall. All texts are proposals.
- The soup cannot be finished yet: the school and the ray stop do not exist. Its reward is decided: a pearl and a hint. Waits for the user's approval.

## 2026-12-27: The hero's home
- The user's picture is in the game as a location behind the door on the square (`home_reference.py`). Bed, toy chest, musical shell, fire, pot, cups and the kelp curtain are alive; the class photo can be taken. What the objects do and all remarks are proposals.
- The faces on the photo are silhouettes until the missing one is decided. Mum is missing: she needs the user's wishes and a picture.
- On the map the home is a point under the square, without a drawing of its own. An extension for Mum's bedroom on the square was tried and dropped at the user's wish. Waits for the user's approval.

## 2026-12-27: Town square
- The user's picture is in the game as a location behind the arch of the cleft (`town_square_reference.py`). Clock, notice, lamp, bench, houses, cart and snail are alive; painted fish are replaced by swimming ones. What the objects do and all remarks are proposals.
- The portrait on the notice is a placeholder. Home and street only bring remarks until they exist.
- The map has the square under its own ink next to the octopus. The whole map must be redrawn later for 29 places. Waits for the user's approval.

## 2026-12-27: Draft of the story and quests
- The user set the main story: the town looks for a missing fish, which sits in a prison under the cross on the map. `QUESTS.md` builds 16 main and 12 side quests, 14 mini-games and the inhabitants around it; all of that is a proposal except the lines marked ТВОЁ.

## 2026-12-27: Plan of the world
- The user wants 28 places, passages between them and at most three ways per location. `LOCATIONS.md` has the new scheme in four parts with new numbers; the user accepted 22 places, the other six are proposals. This replaces 10–15 places and 20–30 passages.

## 2026-12-27: New guard crab with a bowl
- The ship's crab now comes from the user's picture (`tools/characters/ship_crab.py`): idle, ask, receive, happy, walk, calm. The old drawings are removed.
- The user's idea: the pearls handed over pile up in the bowl on its head and stay there, also after loading. Puzzle, flags and saves are unchanged. Waits for the user's approval.
- The user wants to pay in parts: the crab takes one or two pearls, keeps them in the bowl and asks for the rest; saves remember it. The remark for that state (`LOOK_SHIP_CRAB_PART`) is a proposal.
- At the user's wish each animation has its own folder with a sheet and a GIF, so that one can be found and redone alone.

## 2026-12-27: Moving water surface
- On the reef, the ship and the cleft the surface at the top of the picture heaves slowly and faint light runs along its waves (`water_surface.gdshader`); rocks, vines and threads stay still. Approved by the user, who wants it in every location where the surface is seen.
- Only one shader in a room may read the screen (`wave_sway`): a second one before it gives it an old picture, and everything drawn in between disappears.

## 2026-12-27: Corals of the reef stand on the rocks
- At the user's request the corals of the picture got wider feet, a few young shoots and ledges of rock or sand under them (`reef_roots.py`). The corals themselves are unchanged. Approved by the user; the rule is now in the prompt template for all locations.
- `tools/locations/prompts/coral_reef.md` is ready for a new picture of the reef.

## 2026-12-27: Reef animations in the detail of the ship
- Starfish, eel and shy fish are drawn anew with many frames; starfish and eel also live between clicks. Clam and chest look as before when closed and open in ten pictures. Two finger corals move their arms, the other corals sway a little, the sand heap and the pale jellyfish have more frames. The old pictures are removed; behaviour, flags and saves are unchanged. Waits for the user's approval.
- The shy fish stays out a little longer, and its pearl no longer sparkles from behind the coral.

## 2026-12-27: Shipwreck rebuilt
- New look from the user's generated picture. Bell, octopus, scallop, hermit crab and barrel are redrawn in detail with many frames; octopus and hermit crab also live on their own between clicks. The old pictures of these objects are removed. The puzzle, flags and saves are unchanged.
- The user decided: detailed objects with many frames are the standard from now on (`ART_BIBLE.md`).
- After the user's review: four anemones of the picture move their arms and one is mirrored onto the right rib (the user approved this way; eight newly drawn ones were rejected), a new inside of the barrel, and a bell that swings by a spring. Fixed: clicking the bell again made its clapper jump; clicks during other reactions restarted their sound.
- `to_grid.py` brings pictures of any generator to one pixel grid; `animation.py` draws the moving parts.
- Remarks for the ship are proposals. The crab and the rope key are still the old drawings; the user will redo the crab next.

## 2026-12-27: Cleft in the rocks
- New passage behind the paid crab, from the user's generated picture: clam with a pearl, shell lantern, remarks, swaying plants, animals behind the walls. The map shows the fish on the dashed line there.
- The user decided: the cleft leads straight to the square, and home is reached from the square. The arch waits for the square.
- The command `/location` fills the prompt for pictures of new locations.
- The user approved the pearl in the clam and the lantern; the new remarks are still proposals. The picture is coarser than the reef, accepted by the user.

## 2026-12-27: Moods
- While speaking the hero squints in thought, opens its eyes wide or beams. New overlays for idle and swim, waiting for approval; the approved frames are unchanged. Which remark has which mood is a proposal.

## 2026-12-27: Cursor between neighbouring objects
- Fixed: moving the mouse straight from one object to another could leave the plain arrow. Only the object under the cursor may reset it now.

## 2026-12-27: Remarks about the background
- A right click on the anchor, crates, lost things, corals, seaweed, stones or any part of the ship on the reef brings a remark, two for each kind except the crates. Texts are proposals.

## 2026-12-26: Talking hero
- The hero opens its mouth while it speaks: new overlays, approved by the user; the old frames are unchanged. It greets the reef in a new game and has a second remark about everything.
- In the main menu the hero only moves its eyes, as the user asked.

## 2026-12-26: Remarks and controls page
- The hero says short remarks with a bubbling voice, on a right click and by itself at important moments. Texts are proposals.
- Names at the cursor were tried and removed: the user wants it as in Freddi Fish.
- The settings list what the mouse and the keys do. New small pixel font.

## 2026-12-26: Save bubble and sleeping hero
- A small shell in a bubble shows that the game has saved. In the pause the hero sleeps beside the buttons and wakes when the game goes on.

## 2026-12-26: Saving and pause
- The game saves itself after every change into one file; the menu offers "Continue" and "New game" with a warning.
- A gear bubble under the inventory shell and Esc open the pause with settings and the way to the menu.

## 2026-12-26: Main menu
- The game starts with an animated menu: the user's picture as background, everything centered. Settings hold volume, fullscreen and language and are remembered.
- Provisional: the title, the font, English and Russian. Open: pause, the way back to the menu, "Continue" (needs saving).

## 2026-12-26: List of locations
- The user named five places (home, school, casino, gym, foundry) and the way after the ship. `LOCATIONS.md` holds them with proposals for the rest.

## 2026-12-26: Map key
- M opens and closes the map once the player has it, in any keyboard layout.
- The user plans 10–15 locations on the map and 20–30 passages that are not drawn; see the open questions in the roadmap.

## 2026-12-26: Vines and exit arrows
- Six vines hang from the reef rocks and answer a click with a swing and their own note.
- Over exits the cursor is a shell arrow, an idea from Freddi Fish with original art. The bottle now stands in a drift of sand.

## 2026-12-26: Wrong item
- New animation `refuse` and a sound: the hero shakes its head when the chosen item does not fit the locked chest or the crab.

## 2026-12-26: Swaying reef
- Corals and seaweed sway when the hero puffs up; Space does the same as a click on it.
- At the user's wish the heap of sand moved to the foreground and hides a sea urchin instead of a pearl, and the bottle was redrawn to match the background. Its inventory icon and large view are unchanged.

## 2026-12-26: Puffing up
- A click on the hero puffs it up; the water it pushes blows away a heap of sand on the reef. This is the first puzzle that needs an idea and not only a click.
- The user will rework the shipwreck, so new things go to the reef for now.

## 2026-12-26: Items used by hand, locked chest
- The user wants the player to choose an item and then use it, so the crab no longer takes pearls by itself. An emptied bubble bursts and grows anew.
- The reef chest is locked; a temporary key lies in the coil of rope in the shipwreck. The pearl inside is a stand-in.

## 2026-12-26: Curious fish
- A school of small fish gathers around the sleeping hero and scatters when it wakes. The user chose the small background fish over larger ones.

## 2026-12-26: The hero falls asleep
- New animations `doze`, `sleep`, `wake` from the same rig; the approved ones are unchanged. `build.py` can draw single animations.
- Checks that wait for a long time run headless: in a window the user's own mouse disturbs them.

## 2026-12-26: Hint by glance
- After 20 seconds without clicks the hero looks at something not found yet, going through the finds in turn.

## 2026-12-26: Bottle and ink map
- The bottle opens from the inventory and turns into the map; places clear of ink after a visit. Art: `tools/ui/map.py`.
- Rooms now have IDs, and the state remembers the current and visited rooms.
- Open: what is under the rest of the ink, and whose octopus it is.

## 2026-12-26: Small things answer a click
- Fish dart away, jellyfish light up, the whale sings, two shells hop, the right amphora bubbles.
- The user approved the ink map, the eel's trade, hints by glance and the sleeping hero.

## 2026-12-26: The hero looks around
- At rest the eyes follow the cursor in 8 directions; when the cursor stays still they follow the whale. The eel makes the hero puff up.

## 2026-12-26: Ambient sound
- Both locations have a looping murmur of water and rare bubbles; the whale sings when it sets off. All synthesized by `tools/audio/build.py`. The ship plays the same murmur lower.
- The user approved the list of reef improvements, see the roadmap.

## 2026-12-26: Sea urchins, chest and eel
- Two sea urchins can be collected and share a bubble like pearls; what they are for is UNDECIDED.
- The chest opens with bubbles, is empty and closes by itself. An eel peeks out of the left amphora when clicked. Both are `ReactingObject` scenes without code of their own.

## 2026-12-26: Living reef
- Fish, a school and pale jellyfish from the user's picture swim in the reef; five plants sway again. On the user's idea a whale's silhouette sometimes passes far behind the ship, left to right.
- The shipwreck keeps its old fish and orange jellyfish.

## 2026-12-26: The user's picture as the reef background
- The reef now uses the user's picture; the old drawn layers, swaying kelp and the sponge are gone (still in git history). Objects moved to free sand; the clam and the brain coral are cut out of the picture.
- The shipwreck keeps its dark look.

## 2026-12-26: No parallax, art in folders
- The user dropped the cursor parallax; layers are now still in both locations and `parallax_layer.gd` is gone.
- Location art is grouped by object; fish, jellyfish, bubbles and glow moved to shared folders. The pictures themselves are unchanged.

## 2026-12-25: Shipwreck and the crab
- Second location: the ship's hold, after the user's reference, without its treasure chest. Drawn by `tools/locations/shipwreck.py` as a real tunnel in perspective.
- Rooms change with `RoomExit` and `RoomLoader` behind a dithered fade. The reef ship was redrawn with a broken deck to match the inside.
- The crab wants three pearls; the reef has two, so a barrel in the ship holds the third.
- After feedback: the wheel became half-buried scenery; plants grow only from sand, barnacles and shells on the wood; added a bell, an octopus in a barrel, a hermit crab and a scallop.
- The player no longer shrinks in three steps between rooms: 48 sizes are drawn from the 3D rig, turned away or toward the viewer.
- Open: nothing lies behind the crab yet. The trader now needs pearls from later locations.

## 2026-12-25: Dark grotto look
- From the user's reference: the reef became a dark grotto with a bright opening, neon corals, glowing jellyfish and larger 3×3 pixels. Branch `feature/dark-reef`.
- Light comes from the opening and from small colored lamps instead of one sun. Same objects, positions and game logic.
- UI, items and shaders use the same pixel size. A whole layer now builds in a few seconds.
- The user approved the look and the larger pixels for the pufferfish too; its concept art is unchanged.

## 2026-12-25: Hints and returning
- The shy fish peeks out by itself until its pearl is taken; the fish itself is clickable too.
- The player returns to its usual place after taking an item, but stays at the clam while the pearl is still inside.

## 2026-12-25: 3D pixel art
- The user likes the pufferfish as 3D pixel art and wants the whole world in that look.
- `canvas.py` now builds solid shapes with depth and lights the whole scene at once: sun, cast shadows, dark hollows. All reef layers, objects and icons re-rendered; faceted mossy rocks, rippled sand, a planked hull, small corals and distant rock towers added.
- Rebuilding one large layer takes about 20–30 s; run layers in parallel.

## 2026-12-25: HD graphics
- Inventory moved to the top left corner; it no longer covers objects.
- Base resolution 1920×1080 instead of 640×360, after a step at 1280×720; all art redrawn by the generators in the same design, with richer shading, sun shafts, caustics, mist, plankton and a vignette.
- Corals are now seated on their support automatically; the shipwreck lies in the sand.
- The user chose Full HD to try. The 1280×720 version is kept in the local git ref `refs/backup/hd-1280x720`. Rendering at 2560×1440 lost the pixel-art look.

## 2026-12-25: Reef details, bottle, cursor
- Sponge, starfish and a shy fish with a second pearl; the half-buried sparkling bottle; a shell cursor.
- The cursor is a system cursor redrawn for the current pixel scale, so it has no lag.

## 2026-12-25: Growing pearl bubble
- Equal items share one bubble that grows, drawn at each size instead of scaled. The user chose this over a counter.
- Added the pufferfish interact animation; objects react on its touch frame.

## 2026-12-25: Pearl and bubble inventory
- User approved the reef. The clam now holds a pearl and serves as a wordless tutorial.
- Added GameState (items, flags, dictionary round trip), ItemData and the bubble inventory.
- First sounds, synthesized by `tools/audio/build.py`.
- Remaining: item names and look need a font and languages.

## 2026-12-25: Coral reef
- First location, drawn by code: layers with cursor parallax, light rays, caustics, swaying plants, bubbles, distant fish.
- Removed free swimming. The player swims in on entry and swims to an object to use it; the clam is the first object.
- Pufferfish re-rendered at 0.75 size; the concept sheet is unchanged.
- Branches: `dev` for work, `feature/...` per task, `main` only for finished stages.

## 2026-12-25: Swimming
- Added the `Player` scene: left click to swim, turn animation, smooth start and stop. The main scene is an empty test area.
- No collisions yet; add them when a location has obstacles.
- Scripted checks must ignore the real mouse: clicks on the fullscreen test window reach the game.

## 2026-12-25: Godot project
- Created the Godot 4.8 project: fullscreen, 640×360 base, integer scaling, F11 toggle, main scene with the pufferfish idling.
- Windowed size is always a whole multiple of the base; otherwise the title bar pushed scaling down to 1×.

## 2026-12-25: Project setup
- Split the original brief into `CLAUDE.md`, path-specific rules and docs. Original kept in `docs/archive/`.
- Settled camera, click controls, early lighting and early serializable state.
- Initialized git.
- Remaining: name, languages and asset sources undecided.
