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
| Right click | Look: the hero tells about it |
| Hover | Highlight, no name |

The cursor is a pointed spiral shell. Over anything clickable it turns gold with a sparkle; over a way to another location it becomes an arrow pointing there (up for the distance). Every click releases a few small bubbles.

## Interaction
Objects offer Look, Talk, Use and Pick Up. Each object defines in data which it supports and which is its default. The character swims to the object before acting and returns to its usual place after taking an item. Playful scenery reacts at once and does not move the character.

**Puffing up:** a click on the resting hero, or Space, makes it puff up and push the water around. Corals and seaweed around sway. It also blows loose sand away and scares fish, but only nearby, so the player first has to bring the hero close. A scare works the same way.

**Remarks:** the hero says short remarks in a bubble, letter by letter with a quiet bubbling voice. By itself: a few words when a new game starts, about the first item of a kind, about the locked chest and about the heap of sand. On a right click: about any object, item or striking part of the background (anchor, crates, corals, seaweed, stones); a second click brings another remark. The background changes neither the cursor nor its brightness, so it is not mistaken for something usable. Its mouth moves while it speaks, and its eyes fit the remark: thoughtful, surprised or happy. A left click hides the bubble. Nothing is written at the cursor, as in Freddi Fish. Built for all locations and items.

**Wrong item:** if an object wants an item and the player uses a different one, the hero shakes its head. The item stays in the inventory.

**Hints:** after 20 seconds without clicks the hero looks twice at a find that is still hidden in the room; the next time at another one. No text or arrows.

**Left alone:** after 50 seconds without the mouse the hero falls asleep with a bubble at its mouth. A school of small fish gathers around it. A click wakes it with a start, and the fish rush off.

## Air bubble inventory
A signature feature: each item floats inside its own bubble. Original art and UI only.

**Look:** round transparent bubbles, soft highlights and reflections, subtle floating, smooth hover effect, item icon inside.

**Behaviour**
- Open and close; select; inspect.
- Use an item on an object in the world; combine two items.
- Items can be removed, or change state after story events.
- Configurable capacity. No duplicate pickups unless the item allows it.

**Pickup sequence:** pickup animation → item flies to the inventory → lands in a free bubble → state updates → item is usable. Includes sound.

**Using an item:** click its bubble and it follows the cursor; then click the object. Items are never handed over by themselves. If the item does not fit, the object reacts as usual and the item returns to its bubble. A right click, Esc or a second click on the bubble puts it back. When the last item leaves, its bubble bursts and a new empty one grows from tiny to full size in the same place.

**Item data:** unique ID, name, description, icon, states, combinations.

**Layout:** a shell button in the top left corner opens a row of bubbles beside it. The row grows with the items (the user's wish): at least 3 bubbles, always one free, for now at most 12; the user decides the final number later. Bubbles that are no longer needed vanish while the row is closed. Decided by the user, not built yet: the map gets a button of its own and no longer takes up a bubble. The row opens by itself on a pickup and then closes, unless the player opened it.

### Tutorial item: pearl
The clam on the coral reef teaches interaction without text: it hops and releases bubbles every few seconds until clicked → opens and shows a sparkling pearl → a second click sends the pearl flying into a bubble. The first three pearls pay the crab in the shipwreck; later ones are for a trader in a later location.

All pearls share one bubble. It grows with each pearl, and the pearls float inside it slightly smaller. No number is shown. One bubble holds up to 10.

### First story item: bottle with a treasure map
Found in the first location, half buried in sand and sparkling. A click on it in the inventory shows it large; a second click pulls the cork, the map comes out and takes the bottle's place in the inventory.

**The map:** fullscreen parchment, opened from the inventory or with M once the player has it, closed by a click outside it, Esc or M. Every place lies under its own ink stain, which melts when the player looks at the map after the first visit. The next place shows faintly through its ink, a little fish marks where the hero is, and a red cross marks the far edge. The rest is blank under an octopus-shaped stain until new locations exist.

Planned by the user: 29 locations on the map for 6–10 hours of play, and passages between them that are not drawn. A location has at most three ways: one back, two onward. In a passage the little fish is on the dashed line between two places. List: `LOCATIONS.md`.

## Dialogue
NPC conversations with subtitles. Branching and remembered choices arrive in Phase 3.

## Quests and puzzles
Quests have objectives and tracked state. Puzzles are environmental and use items or objects. Neither may lead to a dead end.

## Cutscenes
Reusable sequences can combine: character animation and movement, dialogue and subtitles, camera movement and transitions, scene transitions, sound and music, object animation, timed events, gameplay events, input lock and release. Build only what a real cutscene needs.

## Locations and NPCs
Rooms are connected and can be locked or unlocked. The player swims in from an edge on entry.

**Coral reef** (first location): a colorful reef between dark rocks, sunlit water and a broken wooden shipwreck in the distance. A warm glow in the ship hints that it can be entered.

| Object | Reaction |
|---|---|
| Clam | Opens, gives a pearl, then only opens and closes |
| Brain coral | A shy fish peeks out and gives a pearl the first time; until then it shows itself with the pearl every few seconds |
| Bottle | Half buried and sparkling; picked up into its own bubble |
| Heap of sand | Lets out bubbles now and then; a click only stirs it, and the hero stays beside it. When the hero puffs up there, the sand flies off and a sea urchin appears |
| Two sea urchins (a third is under the sand) | Collected into one shared bubble, like pearls; later the trader gives the key to the chest for them |
| Chest | Locked: only rattles. The key opens it with bubbles; inside is a pearl for now |
| Left amphora | An eel peeks out and hides again; the hero puffs up |
| Right amphora | Lets out bubbles |
| Two shells on the sand | Hop |
| Vines on the rocks, three on each side | Swing, release bubbles and sound a note, each its own; they also swing when the hero puffs up nearby |
| Fish | Dart ahead |
| Jellyfish | Light up |
| Whale | Sings |
| Starfish | Wakes up and waves |
| Shipwreck | Exit: the player swims into the distance, getting smaller |

Life in the background: fish, jellyfish, and now and then a whale far behind the ship. Its song starts as it sets off.

**Shipwreck** (second location): the user's picture. Inside of the hull, deck gone, light falling through.

| Object | Reaction |
|---|---|
| Holes in the left side | Exit back to the reef |
| Crab | Guards the passage at the far end; see below |
| Barrel | Opens like the clam and gives the third pearl |
| Ship's bell | Swings and rings; every further click pushes it again |
| Standing barrel | An octopus comes out with the lid on its head, looks around, waves and lifts the lid like a hat; now and then it peeks out by itself |
| Coil of rope | The key to the reef chest lies in it, for now |
| Hermit crab | Hides in its shell, then looks out again |
| Large scallop on the wall | Opens; somebody shy looks out |

Five sea anemones move their arms all the time. The wheel, the lantern, the chain, the planks and the hull are scenery with remarks.

**Crab, the first puzzle.** No words: a bubble over the crab shows the pearls it still wants, three at first, bright for those the player has and dark for the missing ones. It appears once on arrival and on every click. The crab takes any number: it keeps one or two pearls in its bowl, looks doubtful and asks for the rest. If the player has a pearl but an empty hand, the inventory opens and the pearl bubble hops. The player chooses the pearls in the inventory and then clicks the crab; all carried pearls it still needs fly one by one into the bowl on its head and pile up there. With three it is pleased, steps aside for good and keeps the pearls in the bowl. There are four pearls up to here: clam, shy fish, barrel, chest. Nothing else takes them, so there is no dead end.

Once the crab is paid, the far opening of the hull leads on to the cleft.

**Cleft in the rocks** (a passage between the ship and the town square): the user's picture. A dark hole on the left leads back to the ship. The user approved the uses of the objects:

| Object | On click |
|---|---|
| Clam on the ledge | Opens, then gives a pearl for the trader |
| Shell lantern | The hero lights it or puts it out; it is unlit again on the next visit |

The lit arch on the right leads to the town square.

**Town square**: the user's picture, without a crowd; the townsfolk appear only in the user's later cutscene. The arch on the left leads back to the cleft. The user chose the objects; what each one does is a proposal:
- Clock on the shell tower: the hands race around, the bell rings.
- Notice post: the sheet flutters and the hero says the goal. It shows the missing boxfish with his scarf (after the user's picture).
- Lamp: lights up and goes out. Bench: a small fish looks out from under it. Snail: hides in its shell.
- Door and round window of the left house, window of the middle house: somebody with bright eyes looks out. Who lives there is UNDECIDED.
- Cart: the lid opens and shells hop inside.

The door of the hero's home on the right leads inside, the lane in the depth leads to the street. Nothing on the square can be picked up yet.

**The street** (a passage between the square, the school and the ray stop): the user's picture. The arch on the left leads back to the square. The user chose the objects; what each one does is a proposal:
- Scarves and socks on the line: swing. Shell lamps: light up one after another and ring. All of them also move when the hero puffs up near them.
- Letter box: spits out a letter and catches it again.
- Round window: somebody opens the shutters and looks at the hero through a spyglass. Who lives there is UNDECIDED.
- Signpost: the boards spin and stop where they were. Rays glide past far away.

- Hermit crab in the yard: lives in a tin can, boasts of the treasures on the bench, is ashamed of the can and asks for a beautiful shell. The clapper of the school bell hangs on an antenna as a jewel. When the player hands the shell over, by an answer in the talk or from the inventory, the crab jumps out of the can, blushes without a home, backs into the shell and gives the clapper away; the empty can stays in the yard. The user chose the crab and the exchange; all words are proposals.

The path in the depth leads to the school corridor, the one between the posts on the right to the ray stop. The shell for the crab comes from the betta girl in the classroom.

**The school corridor** (a passage between the street, the classroom and the library): the user's picture. The door on the left leads back to the street. The user chose the objects and wanted the bell smaller than in the picture and without its clapper; what the objects do and all remarks are proposals:
- Bell: swings without a sound, the hero notices that the clapper is gone. The clapper from the hermit crab is used on it and stays; from then on it rings loudly at every click and puff.
- Four lockers open on a click: two eyes in the dark, a crowd of bubbles, a tentacle that waves and pulls the door shut, a forgotten sock that smells. The yellow locker of the missing pupil stands apart under algae and only rattles.
- Drawings on the board: the sun smiles and turns, the octopus jumps, the crab dances, the boat rocks on its waves.
- Trophies jump, then the empty round place in the cabinet lights up. What stood there is UNDECIDED.
- Scarves and bags swing, also from a puff; the ball bounces; the red crayon draws a fish that swims off the sheet.

The teacher, an old turtle (the user's picture), floats on the right of the corridor. He nods off, starts up and pretends that he was awake. In the first talk he waits for the break, praises the questions of the missing pupil and sends the hero to the street for the clapper; afterwards he only asks whether the break has come. If the hero already carries the clapper, he recognizes it and asks to hang it back. After the first ring he starts up, the hero swims to him by itself, and he gives the key to the yellow locker; later he enjoys the break. Every ring startles him. Place, size and texts are proposals.

**Hide-and-seek:** at the first ring six fry rush out of the classroom, announce the game, and the hero closes its eyes and counts to five. The screen is dark meanwhile, so nobody sees where they go (the user's wish). Three hide in the corridor, two in the classroom, one in the library (the user's choice; the user wanted some hidden well). The places are proposals:
- Easy: a coral tail under the red scarf. Medium: a turquoise tail caught in the turquoise locker; the mint one behind a desk.
- Hard, seen only for a moment: behind the teacher's shell, in the eye of the skull, in a gap between the books of the library.
- A giggle sounds when one peeks out. Puffing up nearby makes them peek at once. After a while without clicks the hero looks at them. The cursor does not give them away.
- Whoever is found waits in the corridor; nobody follows the hero (the user's wish). Once all are there, they wake the dozing teacher with their rhyme; the hero thinks of the gatekeeper, or, if he was not seen yet, the fry want to see the toys. Then they swim ahead to the market lane.

**Waking the gatekeeper:** the fry wait beside him. A click makes them shout in vain: he does not hear through the bubble. After a puff bursts it, the rhyme wakes him for good, and the fry swim back to school. Without the fry he nods off again, and the hero says that somebody louder is needed. Awake, he asks what the hero wants in the city and still lets nobody through. Texts are proposals.

**Not built:** the yellow locker, so its key has no use yet; the reason that makes the gatekeeper step aside, and the city behind him.

**The classroom** (behind the middle door of the corridor): the user's picture of a biology lesson. Ten things react to a click: chart, books, skull, drawers, the chalk skeleton that swims around the board, three jars, a seashell and a blue notebook with crosses like those on the hero's map. What they do, the notebook, the empty desk and all remarks are proposals.

The red betta girl (the user's picture) floats in the middle. The user decided that she first tells about the missing pupil, then trades her shell for one pearl and wears the pearl in her clip for good. The shell lies on the desk below her; a click on it starts the talk too. She takes the pearl by an answer or from the inventory, spins around with it and then gives the shell. All texts are proposals.

The seahorse (the user's picture) floats on the left. It is shy, worries that a storm carried the missing pupil off, and only talks: once at length, afterwards it asks for news. The angelfish (the user's picture) floats on the right above the empty desk, a know-it-all that has a theory about a treasure and points to the crosses in the notebook. It only talks too. Places, sizes and texts of both are proposals.

**The library** (behind the right door of the corridor, its only exit so far): the user's picture. The user chose the magical mood, the high shelves, the librarian and the objects; what the objects do and all remarks are proposals:
- Four shining books slip out of their rows, open and fly a round like butterflies. Three lamps shaped like jellyfish swim a few strokes.
- Cabinet: the book about the map rises, its compass races, the lock rattles and stays shut. The hero notices the compass of its own map.
- Globe, ladder on wheels, bell on the desk, wobbly stack and lamp react to a click. Stack, books and jellyfish also feel a puff.
- The librarian, an elderly octopus (the user's picture), sits in an armchair of his own in place of the empty one. He reads, turns pages and lets his tea get cold. The bell on the desk or a click startles him: he looks over his glasses for a while and goes back to his book.
- The first ring of the bell brings the hero to him for a talk; later a click does. He cannot remember where the key of the cabinet is while three books are missing (texts are proposals).
- Cards stand in the three empty places. A click shows one large: the sign of the book and the trace of its last reader, a plate ring with soup, sand with a wet fin, a square bite. The player works out whose it is.
- Great Expeditions stands behind the ladder (the user's choice), its edge just shows. It can be taken only while the ladder is rolled away. Put back on its shelf it glows, and the librarian is glad.
- **Not built:** the cookbook and the atlas, the end of the quest with the bookmark key, opening the cabinet.

**The ray stop** (behind the street, on the edge of the town): the user's picture, a golden evening. The arch on the left leads back to the street, the user marked the gate on the right as the way to the market lane, and kept the six stones of the picture. What the objects do and all remarks are proposals:
- Bell: swings and rings. Suitcases: hop, the smallest one highest; both also feel a puff.
- Timetable: the picture cards turn over one after another until every one is back in its place.
- Bubble machine: the crank turns, the balls jump, a large bubble comes out, floats up and bursts.
- Road stones: light up and sound one after another like piano keys. Lamp: can be lit and put out.
- Three rays cross the sky behind the roof and dart when clicked; the seaweed flag always waves.
- The gate on the right leads to the market lane.
- **Not built:** the way to the wild places, which only brings a remark. That it is the dark drop beside the pier is PROPOSED. The old manta, the young ray, the sea cucumber with the seasoning, the quest of the first flight (its draft names five stones, the picture has six) and the travelling by ray.

**The market lane** (a passage between the ray stop, the shop and the market): the user's picture, evening with all lamps lit. The gate on the left leads back to the ray stop. The user chose the objects and exits; what the objects do and all remarks are proposals:
- Three signs swing on their chains: the pretzel turns like a wheel, the scissors snip, the teapot boils and blows bubbles.
- Toy window: the boat rides on waves, the top spins, the wound-up whale jumps and blows a fountain.
- Fruit cart: the fruits hop, one falls out, bounces on the paving and jumps back.
- Garland: the seven lanterns go out and light up again one after another like a scale. Signs, cart and garland also feel a puff.
- Gatekeeper: a parrotfish (the user's picture), big and fierce to look at but kind, asleep in a bubble that fills the whole archway to the market (the user's decision). A click makes the bubble wobble. Puffing up near it bursts it, but he falls asleep again and blows a new one, so the way stays closed.
- **Not built:** waking the gatekeeper for good, the market behind him, and the shop, whose door is open from the start (the user's decision). The door only brings remarks.

**The hero's home**: the user's picture, one shared room with the child's corner on the left, the hearth and kitchen in the middle and Mum's bedroom behind a curtain of kelp at the far right. The door on the left leads to the square. The user chose the objects and the class photo as the only thing to get; what the others do is a proposal:
- Mum (the user's picture) floats by the stove. The user chose the way of talking: phrases in a bubble and two or three answers. She tells the news, gives the class photo and asks for three seasonings from the ship, the school and the ray stop. Every answer leads there. The texts are proposals. **Not built:** the seasonings and the end of the soup, for which she gives a pearl and a hint where to go next (the user's decision).
- Class photo above the toy chest: Mum takes it down and gives it in the talk; a nail and a pale patch stay on the wall. It shows the whole class: angelfish, seahorse and betta above, the hero and the missing boxfish side by side below; on the item icon only these two.
- Bed: springs. Toy chest: a toy octopus jumps out on a spring. Musical shell: turns its crank and plays a tune.
- Pot: the lid hops over the bubbles. Cups: ring one after another. Fire: flares up.
- Kelp curtain: sways, and the hero says that one does not go in without asking.
- The empty lower shelf waits for finds.

## Progression and saves
Tracked and saved: discovered objects, collected items and their states, completed quests, unlocked locations, dialogue choices, solved puzzles, story events, viewed cutscenes.

The game saves itself after every change; there is one save. A shell in a small bubble rises in the lower right corner each time. The hero returns to the location where the player stopped.

## Pause
The gear bubble under the inventory shell or Esc stops the game: continue, settings, main menu, quit. The hero swims to the buttons and sleeps there until the game goes on. Esc first empties the hand or closes the map.

## Main menu
The title and the buttons Play, Settings and Quit stand in the center over a living sea made from the user's picture. The hero waits there, only follows the cursor with its eyes and swims off when the game starts. With saved progress the first button is "Continue", and a new game asks before it erases the old one. The title shown is a working one.

## Settings and accessibility
Built in the menu: volume, fullscreen, language (English and Russian, PROPOSED). A page lists what the mouse and the keys do; they cannot be changed. Planned: subtitles. Further accessibility options: undecided.

## Open questions
- Target audience and approximate length.
- Game languages.
- Source of backgrounds, NPCs, items, sound and music.
