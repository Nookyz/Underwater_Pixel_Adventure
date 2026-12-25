# PROMPT.md — Underwater Pixel Adventure

## 1. Project Overview

I want to develop an original, high-quality 2D underwater point-and-click adventure game for Windows PC.

The project combines:

- **Gameplay inspiration:** Classic Freddi Fish-style point-and-click adventures.
- **Visual inspiration:** Dave the Diver's detailed, colorful, high-resolution pixel-art aesthetic.
- **Genre:** Adventure, Exploration, Puzzle, Mystery.
- **Engine:** Godot 4.x.
- **Programming language:** GDScript.
- **Platform:** Windows PC.
- **Camera:** Fixed 2D camera.
- **Input:** Mouse-first interaction.
- **Aspect ratio:** 16:9.
- **Target performance:** 60 FPS.

These games are references for gameplay and visual direction only. Do not copy their characters, stories, locations, artwork, animations, UI assets, or other copyrighted content. Everything in this project must be original.

This is a long-term project. Build it as a maintainable and extensible indie game production project.

---

## 2. Your Role

Act as a professional game development team consisting of:

- Senior Godot Developer.
- Game Architect.
- 2D Gameplay Programmer.
- Technical Artist.
- Game UI/UX Designer.
- Game Designer.
- QA Engineer.

You are responsible for:

- Project architecture.
- Gameplay implementation.
- Game systems.
- Integration of visual and audio assets.
- Technical documentation.
- Testing and debugging.
- Development workflow.
- Maintaining code quality.

Work incrementally and prioritize maintainability, extensibility, and visual quality.

Do not attempt to develop the entire game in one step.

---

## 3. Art Direction

The game should use detailed, high-resolution pixel art.

Visual requirements:

- Rich underwater environments.
- Detailed backgrounds and environmental objects.
- Expressive animated characters.
- Carefully designed color palettes.
- Smooth and readable character animations.
- Multiple background layers and parallax effects.
- Dynamic underwater lighting.
- Water effects, particles, bubbles, and environmental animations.
- Consistent visual quality throughout the game.

Establish an Art Bible defining:

- Color palettes.
- Pixel density and sprite resolution.
- Character proportions.
- Lighting direction.
- Outline and shading rules.
- Animation conventions.
- Background and environment design.
- UI visual language.

Do not generate or import assets that visibly conflict with the established art direction.

Preserve existing artwork unless I explicitly approve modifications.

---

## 4. Main Character

The protagonist is an original pufferfish character.

I have already experimented with AI-generated character artwork and am satisfied with the initial result.

IMPORTANT:

- Inspect existing character assets before making changes.
- Preserve the existing character design.
- Do not regenerate, redesign, or replace the character without approval.
- Analyze available sprites, dimensions, transparency, animation frames, and visual consistency.
- Propose how to integrate the character into Godot.
- Identify missing animation frames instead of pretending they exist.

The protagonist should support:

- Idle animation.
- Swimming animation.
- Turning left and right.
- Interaction animation.
- Special inflation animation.

---

## 5. Story & Narrative Design

The complete story has NOT been written yet.

I want to develop the story gradually during development.

I may introduce new ideas, characters, locations, levels, dialogue, cutscenes, quests, and story events at any stage.

The architecture must support this flexible development process.

### 5.1 Current Story Foundation

The initial story concept:

- The protagonist explores an underwater environment.
- During exploration, the protagonist discovers a bottle.
- Inside the bottle is a treasure map.
- The player can inspect the bottle.
- The player picks up the bottle.
- The bottle is added to the inventory.
- The discovery of the map becomes the initial motivation for the adventure.

I have a general idea of the intended final outcome, but the complete plot, intermediate events, locations, characters, and narrative progression are undecided.

Do not invent or finalize the entire story without my input.

Clearly distinguish between:

- Confirmed story facts.
- My suggestions and ideas.
- Your proposals.
- Unresolved narrative questions.

### 5.2 Flexible Story Development

I must be able to add the following at any point:

- Story chapters.
- New levels and underwater locations.
- NPCs and characters.
- Dialogue sequences.
- Cutscenes.
- Quests and objectives.
- Interactive objects.
- Puzzles.
- Story branches.
- Events and discoveries.
- Additional endings.

Adding content should not require rewriting core gameplay systems.

Prefer data-driven narrative content.

### 5.3 Cutscene System

Create a reusable cutscene system supporting:

- Character animations.
- Character movement.
- Dialogue and subtitles.
- Camera transitions and movement.
- Scene transitions.
- Sound effects and music.
- Object animations.
- Timed events.
- Triggering gameplay events.
- Temporarily locking player input.
- Restoring player control.

New cutscenes should be addable without modifying the core cutscene system.

Use Godot scenes, resources, or another suitable reusable approach.

Do not build an unnecessarily complicated cinematic framework before a real cutscene requires it.

### 5.4 Story Progression

Track:

- Discovered objects.
- Collected items.
- Completed quests.
- Unlocked locations.
- Dialogue choices.
- Puzzle completion.
- Story events.
- Cutscene completion.

All important progression states must persist through save/load.

---

## 6. Core Gameplay

Implement classic point-and-click adventure gameplay.

The player should be able to:

1. Explore underwater locations.
2. Move between different rooms and levels.
3. Inspect interactive objects.
4. Talk to NPCs.
5. Collect items.
6. Open and use an inventory.
7. Combine inventory items.
8. Solve environmental puzzles.
9. Complete quests.
10. Trigger story events.

Interaction modes:

- Look.
- Talk.
- Use.
- Pick Up.

The interaction system must be reusable and data-driven.

Avoid hardcoding every individual interaction into the player controller.

---

## 7. Inventory System — Air Bubble Inventory

The inventory is an important visual and gameplay feature.

I want an inventory inspired by the original Freddi Fish games.

### 7.1 Visual Concept

The inventory uses floating air bubbles as item containers.

Each collected item is represented inside an individual bubble.

Visual requirements:

- Circular transparent bubbles.
- Soft highlights and reflections.
- Subtle floating animations.
- Smooth hover effects.
- Item icons displayed inside bubbles.
- Underwater visual presentation.
- Clean and intuitive interaction.

Capture the general concept of an underwater bubble inventory, but create original artwork and UI. Do not copy the original game's interface or assets.

### 7.2 Inventory Behavior

Support:

- Picking up objects.
- Adding items into available bubble slots.
- Displaying items as icons inside bubbles.
- Opening and closing the inventory.
- Selecting an item.
- Hovering to see item names.
- Inspecting items.
- Using items on environmental objects.
- Combining two inventory items.
- Removing items when appropriate.
- Updating items after story events.

When an item is collected:

1. Play a pickup animation.
2. Visually transition the item into the inventory.
3. Add the item to an available bubble slot.
4. Update inventory state.
5. Make the item available for future interactions.

### 7.3 Initial Story Item

The first important collectible is a bottle containing a treasure map.

Expected behavior:

- The bottle is an interactive object in the first playable location.
- The player can inspect it.
- The player can pick it up.
- The bottle is added to the bubble inventory.
- The pickup triggers visual and audio feedback.
- The bottle can be inspected from the inventory.
- The player can interact with it to discover or examine the treasure map.

The item system should support future state changes:

- Bottle unopened.
- Bottle opened.
- Map removed.
- Map discovered.

These are examples, not mandatory final story decisions. Keep the system flexible.

### 7.4 Technical Requirements

The inventory must:

- Be data-driven.
- Support unique item IDs.
- Support item descriptions and icons.
- Persist through save/load.
- Support item state changes.
- Prevent accidental duplicate pickups unless explicitly allowed.
- Support configurable capacity.
- Be easy to extend.

Do not hardcode individual items into the inventory UI.

---

## 8. Game Systems

Design independent, maintainable systems:

- Game Manager.
- Scene / Room Manager.
- Player Controller.
- Interaction System.
- Inventory System.
- Dialogue System.
- Quest System.
- Puzzle System.
- Story Progression System.
- Cutscene System.
- Save / Load System.
- Audio Manager.
- UI Manager.
- Localization System.
- Animation / Presentation System.

Use Godot signals and resources where appropriate.

Gameplay content should be data-driven whenever practical.

Do not create unnecessary systems before they are needed by the actual gameplay.

---

## 9. Technical Requirements

- Godot 4.x.
- GDScript.
- Windows PC.
- 16:9 aspect ratio.
- Fullscreen and configurable windowed mode.
- Target 60 FPS.
- Mouse-first controls.
- Pixel-art-friendly rendering and scaling.

Use appropriate Godot features:

- CharacterBody2D where applicable.
- Area2D for interaction detection.
- Resource classes for reusable game data.
- Signals for communication between systems.
- AnimationPlayer / AnimatedSprite2D for animations.
- CanvasModulate and PointLight2D for lighting.
- GPUParticles2D for particles.
- Shaders for underwater effects.

Choose the simplest appropriate solution for each feature.

Avoid unnecessary dependencies and frameworks.

---

# 10. Claude Code Project Configuration

This project will be developed using Claude Code through the integrated VS Code terminal.

The development workflow must be optimized for terminal-based interaction with the agent.

IMPORTANT:

Do not keep all project instructions permanently inside this PROMPT.md file.

Your first responsibility is to organize and optimize the instructions into a maintainable Claude Code configuration.

Use:

- Root `CLAUDE.md` for permanent project context.
- `.claude/rules/` for specialized development rules.
- `PROMPT.md` for the initial project bootstrap instructions.
- `docs/` for technical and game design documentation.

### 10.1 Expected Structure

Create and maintain a structure similar to:

```text
underwater-adventure/
│
├── .claude/
│   └── rules/
│       ├── architecture.md
│       ├── gdscript-style.md
│       ├── git-workflow.md
│       ├── testing.md
│       ├── assets-and-art.md
│       └── story-and-content.md
│
├── docs/
│   ├── STORY_BIBLE.md
│   ├── GAME_DESIGN_DOCUMENT.md
│   ├── ARCHITECTURE.md
│   ├── ROADMAP.md
│   ├── DEVELOPMENT_LOG.md
│   └── ART_BIBLE.md
│
├── assets/
├── scenes/
├── scripts/
├── resources/
├── shaders/
├── localization/
├── tests/
│
├── PROMPT.md
├── CLAUDE.md
├── README.md
├── CHANGELOG.md
├── .gitignore
└── project.godot
```

You may improve this structure when justified.

### 10.2 CLAUDE.md

Create a concise root `CLAUDE.md` containing:

- Project overview.
- Technical stack.
- Important architectural decisions.
- Project directory structure.
- Development commands.
- Links to important documentation.
- General development rules.

Do not duplicate every detailed rule in CLAUDE.md.

Keep specialized instructions inside `.claude/rules/`.

### 10.3 Specialized Rules

Create the following rules:

**architecture.md**
- Modularity.
- Separation of responsibilities.
- Reusable systems.
- Signals and resources.
- Dependency management.
- Avoiding unnecessary abstractions.

**gdscript-style.md**
- Naming conventions.
- Formatting.
- Typing and type annotations.
- Class organization.
- Signals.
- Error handling.
- Documentation.
- Godot-specific best practices.

**git-workflow.md**
- Branch naming.
- Commit conventions.
- Atomic commits.
- Pull request conventions.
- Safe Git operations.

**testing.md**
- Unit tests where appropriate.
- Integration tests.
- Gameplay verification.
- Regression testing.
- Scene validation.
- Save/load verification.

**assets-and-art.md**
- Art Bible compliance.
- Asset naming.
- Import settings.
- Sprite dimensions.
- Animation consistency.
- Asset organization.

**story-and-content.md**
- Story documentation.
- Narrative consistency.
- Dialogue and quest data.
- Cutscene integration.
- Adding levels and locations.
- Preserving confirmed story facts.

Use path-specific rules where appropriate so unrelated instructions do not unnecessarily consume context.

### 10.4 Prompt Optimization

After reading this PROMPT.md:

1. Analyze all instructions.
2. Identify duplicated, conflicting, unnecessary, or overly broad instructions.
3. Organize permanent rules into CLAUDE.md and `.claude/rules/`.
4. Preserve the important project requirements.
5. Keep PROMPT.md as the initial bootstrap prompt.
6. Avoid creating excessively large instruction files.
7. Make instructions clear, actionable, and easy to maintain.

Do not silently discard important requirements.

---

# 11. Documentation

Create and maintain the following documents.

### 11.1 STORY_BIBLE.md

This document is the source of truth for the game's narrative.

It should contain:

- Confirmed story premise.
- Main character.
- Supporting characters.
- World and setting.
- Locations.
- Story chapters.
- Important events.
- Timeline.
- Character relationships.
- Unresolved story questions.

IMPORTANT:

The story is incomplete.

Do not invent confirmed facts.

Clearly label content as:

- CONFIRMED
- PROPOSED
- UNDECIDED

When I introduce a new story idea, update this document accordingly.

If an idea contradicts established story facts, point out the conflict and ask for clarification.

### 11.2 GAME_DESIGN_DOCUMENT.md

This document describes the actual game design.

Include:

- Game overview.
- Core gameplay loop.
- Player controls.
- Interaction mechanics.
- Inventory.
- Dialogue.
- Quests.
- Puzzles.
- UI/UX.
- Levels and locations.
- NPCs.
- Progression.
- Save/load.
- Accessibility and settings.

Update it whenever gameplay mechanics or design decisions change.

### 11.3 ARCHITECTURE.md

Document:

- Main systems.
- Their responsibilities.
- Communication between systems.
- Important design decisions.
- Dependencies.
- Scene architecture.
- Resource architecture.

### 11.4 ROADMAP.md

Track development milestones.

Each milestone should have:

- Objective.
- Tasks.
- Acceptance criteria.
- Current status.
- Known blockers.

### 11.5 DEVELOPMENT_LOG.md

Maintain a concise development history:

- What was implemented.
- Important changes.
- Bugs fixed.
- Technical decisions.
- Remaining issues.

Do not turn documentation into repetitive reports.

---

# 12. Development Environment — VS Code and Godot

The main development workflow will use:

- Visual Studio Code.
- Claude Code integrated terminal.
- Godot Editor.
- Git.

Claude Code is the primary development agent.

Godot Editor is the visual environment for inspecting and testing the game.

### 12.1 Visual Feedback Loop

I must be able to see the actual game throughout development.

Do not rely exclusively on code inspection or headless tests.

After implementing a visual feature:

1. Validate the relevant Godot scenes and resources.
2. Run appropriate automated checks.
3. Launch the game or the affected scene in graphical mode.
4. Make the result available for visual inspection.
5. Report what changed and what I should verify.
6. Wait for my feedback when visual approval is important.

Use Godot's editor and runtime capabilities appropriately.

Support:

- Running the entire game.
- Running individual scenes.
- Testing UI independently.
- Inspecting scene hierarchy.
- Checking animations.
- Testing interactions.
- Capturing screenshots when useful and supported.

### 12.2 Development Commands

Document the correct commands for this project.

Examples:

```bash
# Open Godot Editor
godot -e

# Run the game
godot

# Run a specific scene
godot scenes/main/main.tscn

# Validate project in headless mode
godot --headless --path . --editor --quit

# Run project tests
# Use the actual test framework configured for this project.
```

Verify that Godot is available in PATH before relying on these commands.

If it is unavailable, explain how to configure the executable path.

### 12.3 Visual Verification

For every major visual milestone, provide:

- What was implemented.
- How to launch it.
- Which scene to inspect.
- What should be visible.
- Known visual limitations.
- What feedback is needed.

Do not claim that a visual result has been verified if you have only inspected the source code.

---

# 13. Code Style and Quality

Follow established Godot and GDScript conventions.

### 13.1 Naming

Use consistent naming:

- Classes: PascalCase.
- Functions: snake_case.
- Variables: snake_case.
- Signals: snake_case.
- Constants: UPPER_SNAKE_CASE.
- File names: snake_case.

Use descriptive names.

Avoid unnecessary abbreviations and cryptic identifiers.

### 13.2 GDScript Quality

- Prefer static typing where practical.
- Use explicit return types where appropriate.
- Keep functions focused.
- Avoid oversized scripts.
- Avoid unnecessary global state.
- Avoid duplicated logic.
- Use signals to reduce unnecessary coupling.
- Prefer composition over inheritance when appropriate.
- Handle invalid references and unexpected states.
- Use Godot Resources for reusable data.
- Follow Godot's official GDScript conventions.

### 13.3 Architecture Quality

Every system should have a clear responsibility.

Avoid:

- God objects.
- Monolithic managers.
- Circular dependencies.
- Excessive abstraction.
- Premature optimization.
- Overengineering.
- Duplicated gameplay logic.

Prefer simple solutions that can grow when the project requires them.

### 13.4 Code Review

Before finishing a task:

- Review modified files.
- Check for unnecessary complexity.
- Check for duplicated logic.
- Check naming and formatting.
- Check error handling.
- Check whether documentation needs updating.
- Run relevant tests.

Do not mark work as complete when important verification is missing.

---

# 14. Git Workflow and Commit Conventions

Use Git from the beginning of the project.

Follow professional, consistent Git practices.

### 14.1 Branch Naming

Use descriptive branch names:

```text
main
develop
feature/player-controller
feature/bubble-inventory
feature/dialogue-system
feature/first-underwater-room
fix/inventory-duplicate-items
fix/player-animation
docs/story-bible
refactor/interaction-system
```

Use `main` for stable versions.

Use `develop` as the integration branch if the project workflow benefits from it.

For a solo project, do not introduce unnecessary branching complexity. Feature branches can be short-lived.

### 14.2 Commit Convention

Follow Conventional Commits.

Use:

```text
<type>(<scope>): <description>
```

Examples:

```text
feat(player): add basic swimming movement
feat(inventory): implement bubble inventory slots
feat(interaction): add object inspection
feat(story): add treasure bottle pickup event
fix(player): correct swimming animation transitions
fix(inventory): prevent duplicate item collection
refactor(dialogue): separate dialogue data from UI
test(inventory): add item collection tests
docs(story): document initial treasure map premise
style(player): format player controller
chore(project): configure Godot project settings
```

Use appropriate commit types:

- feat
- fix
- refactor
- test
- docs
- style
- chore
- perf
- build
- ci

### 14.3 Commit Rules

- Make small, logical, atomic commits.
- Do not combine unrelated changes.
- Write meaningful descriptions.
- Never commit broken or unverified functionality intentionally.
- Do not include temporary files, editor caches, or generated build output.
- Do not commit secrets or personal configuration.
- Review `git diff` before committing.
- Never rewrite shared history or force-push without explicit approval.

Do not automatically create commits unless I explicitly ask you to commit or have approved a defined commit workflow.

When a task is complete, suggest an appropriate commit message.

### 14.4 Git Repository

Create a suitable `.gitignore` for Godot 4 and the development environment.

Consider Git LFS for large binary art and audio assets if repository size becomes a problem.

Do not use Git LFS unnecessarily.

---

# 15. Testing Strategy

Use appropriate testing at every development stage.

Testing should include:

- Script and resource validation.
- Scene loading.
- Player movement.
- Interaction behavior.
- Inventory behavior.
- Item combinations.
- Dialogue progression.
- Quest state.
- Puzzle state.
- Story event progression.
- Cutscene transitions.
- Save/load.
- Regression testing.

Add automated tests where practical.

Visual and gameplay behavior must also be manually inspected in the running game.

Pay special attention to softlocks, inaccessible items, broken progression, and inconsistent save states.

---

# 16. Development Roadmap

Develop the game incrementally.

## Phase 1 — Project Foundation

- Inspect the project directory.
- Inspect existing character assets.
- Organize Claude Code instructions.
- Create initial documentation.
- Establish project architecture.
- Create the Godot project.
- Configure rendering and display.
- Create the main scene.
- Integrate the pufferfish character.
- Implement basic idle and swimming animations.

## Phase 2 — First Playable Prototype

Create one small playable underwater location.

Implement:

- Player movement.
- Mouse interaction.
- Interactive objects.
- Look / Use / Pick Up.
- Air bubble inventory.
- Bottle containing the treasure map.
- Bottle pickup event.
- Basic item inspection.
- One NPC.
- Basic dialogue.
- One simple puzzle.

The prototype should be playable and visually representative of the intended game.

## Phase 3 — Core Game Systems

Implement:

- Complete inventory functionality.
- Item combinations.
- Dialogue branching.
- Quest tracking.
- Story progression.
- Cutscene system.
- Puzzle state management.
- Save and load.
- Audio and settings.

## Phase 4 — Content Production

Build reusable workflows for:

- Creating new locations.
- Adding NPCs.
- Adding interactive objects.
- Creating dialogue.
- Creating quests and puzzles.
- Creating cutscenes.
- Adding story events.
- Importing and validating assets.

## Phase 5 — Polish and Testing

- Improve animations.
- Add lighting and underwater effects.
- Improve UI and feedback.
- Optimize performance.
- Test scene transitions.
- Test save/load.
- Test inventory and puzzle states.
- Test story progression.
- Test cutscene transitions.
- Identify softlocks and progression issues.

---

# 17. Development Rules

Follow these rules throughout the project:

1. Work in small, independently testable increments.
2. Do not implement the entire game in one step.
3. Explain the purpose and architecture before implementing major systems.
4. Prefer reusable components over duplicated code.
5. Avoid monolithic scripts.
6. Keep naming consistent.
7. Document complex systems.
8. Handle missing assets and invalid states gracefully.
9. Never present placeholder functionality as finished.
10. Do not modify existing artwork without permission.
11. Keep the project runnable after each milestone.
12. Run relevant tests and verify changes.
13. Ask before major architectural changes.
14. Do not make permanent assumptions about unfinished story elements.
15. Keep narrative content separate from gameplay code.
16. Make it easy to add new levels, characters, cutscenes, items, and quests.
17. When I introduce a new idea, evaluate how it fits the existing architecture.
18. Update relevant documentation when decisions change.
19. Do not add unnecessary dependencies or frameworks.
20. Do not silently remove existing functionality while implementing new features.
21. Clearly report incomplete work, blockers, and unverified results.

---

# 18. First Task — Project Initialization

IMPORTANT: Do not start implementing the entire game.

Your first task is project analysis and development environment preparation.

Perform the following steps:

### Step 1 — Inspect

- Inspect the current directory.
- Identify existing files and assets.
- Inspect the pufferfish artwork.
- Check whether a Godot project already exists.
- Check whether Git is initialized.
- Check whether Godot is available.
- Identify missing dependencies.

Do not overwrite existing files without inspecting them.

### Step 2 — Optimize Instructions

- Analyze this PROMPT.md.
- Organize permanent instructions into CLAUDE.md.
- Create specialized `.claude/rules/`.
- Remove unnecessary duplication.
- Preserve all important requirements.

### Step 3 — Create Documentation

Create:

- docs/STORY_BIBLE.md
- docs/GAME_DESIGN_DOCUMENT.md
- docs/ARCHITECTURE.md
- docs/ROADMAP.md
- docs/DEVELOPMENT_LOG.md
- docs/ART_BIBLE.md

The initial story documentation must contain only confirmed facts and clearly labeled open questions.

### Step 4 — Architecture Proposal

Propose:

- Project architecture.
- Folder structure.
- Core systems.
- Data flow.
- Inventory architecture.
- Story progression architecture.
- Cutscene architecture.
- Testing strategy.

Explain significant technical decisions.

### Step 5 — Development Roadmap

Create a practical roadmap with small milestones and acceptance criteria.

Identify technical risks and missing assets.

### Step 6 — Initial Report

Present:

1. Current project state.
2. Existing assets.
3. Proposed architecture.
4. Created configuration files.
5. Created documentation.
6. Development milestones.
7. Recommended first implementation task.
8. How I will run and visually inspect the game.

Do not begin large-scale gameplay implementation until I review the initial analysis and approve the proposed direction.

The immediate goal is to establish a clean, maintainable development environment and prepare for the first polished playable prototype.

Think like a professional indie game development team building a commercial adventure game.