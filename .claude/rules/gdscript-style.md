---
paths:
  - "**/*.gd"
---

# GDScript style

Follow the official Godot GDScript style guide. Indent with tabs.

- Classes and node names `PascalCase`; functions, variables, signals and files `snake_case`; constants `UPPER_SNAKE_CASE`; private members start with `_`.
- Signals are named in the past tense: `item_collected`.
- Descriptive names, no cryptic abbreviations.
- Static typing everywhere practical, including return types and typed arrays.
- Class order: `class_name`, `extends`, doc comment, signals, enums, constants, `@export`, public vars, private vars, `@onready`, built-in callbacks, public methods, private methods.
- Keep functions focused and scripts small; split a script that gains a second responsibility.
- Check references that can be freed or missing. Use `push_error` / `push_warning` with the ID or path involved.
- Use `##` doc comments for public classes and non-obvious behaviour. Comment why, not what.
- Player-facing text goes through `tr()` with a localization key.
