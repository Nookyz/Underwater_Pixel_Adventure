---
paths:
  - "assets/**"
  - "shaders/**"
  - "tools/**"
  - "docs/ART_BIBLE.md"
---

# Assets and art

- `docs/ART_BIBLE.md` defines the style. Do not add assets that visibly conflict with it.
- Existing artwork is approved. Do not edit, regenerate or replace it without permission.
- Name missing frames or assets openly; label placeholders as placeholders.
- Files are `snake_case`, frames are `<animation>_<NN>.png`. Group by subject: `assets/characters/<name>/`, `assets/locations/<name>/<object>/` (layers in `background/`), `assets/creatures/<name>/` for animals shared by locations, `assets/effects/`, `assets/items/`, `assets/ui/`, `assets/audio/`.
- Keep things apart so the user can find and redo one alone: one folder per object, and for a character one folder per animation with its sheet and a GIF to look at.
- Import pixel art with nearest filtering, lossless compression and no mipmaps.
- Keep one pixel density: never scale sprites by fractions or mix pixel sizes.
- All animations of a character share one frame size and pivot.
- New location: reuse `tools/locations/canvas.py` and the shared parts; render to `assets/locations/<name>/`.
- To save tokens, view a sprite sheet or preview, not every frame. Take sizes and timings from `metadata/animation_config.json`.
