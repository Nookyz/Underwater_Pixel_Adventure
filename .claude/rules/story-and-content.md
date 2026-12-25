---
paths:
  - "docs/STORY_BIBLE.md"
  - "resources/**"
  - "localization/**"
---

# Story and content

- `docs/STORY_BIBLE.md` is the only source of truth for the story.
- Labels: CONFIRMED (the user stated or approved it), PROPOSED (an idea, noting whether it is the user's or Claude's), UNDECIDED (open question). Only the user can move something to CONFIRMED.
- Record new story ideas from the user there. If one contradicts a confirmed fact, name the conflict and ask.
- Keep narrative in data, separate from gameplay code. Text goes into `localization/`, referenced by key.
- Content must be addable at any time without core changes: chapters, locations, NPCs, dialogue, cutscenes, quests, objects, puzzles, branches, events, endings.
- New location: own scene, entry points, stable IDs for its interactive objects, no route that can trap the player.
- Cutscenes lock input at the start and always restore it at the end, including when skipped or interrupted.
