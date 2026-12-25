---
paths:
  - "tests/**"
  - "scripts/**/*.gd"
---

# Testing

- Automate logic: inventory, item combinations, item states, quest and puzzle state, story flags, dialogue progression, save/load round trips.
- Check that changed scenes and resources load without errors.
- Check movement, interaction, animation, cutscene transitions and UI by running the game in graphical mode.
- Every fixed bug gets a regression test where practical.
- Look for softlocks, unreachable items, duplicate pickups, broken progression and inconsistent saves.
- No test framework is chosen yet. Propose one before adding it, then record its command in `CLAUDE.md`.
- Report failures and skipped checks plainly.
