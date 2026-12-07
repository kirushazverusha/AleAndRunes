# PROJECT: 2D TOWER DEFENSE

## Visual Identity — Nordic Dark Fantasy

### Core Concept

The game is a 2D Nordic Dark Fantasy Tower Defense.

The world is inspired by:
- Norse mythology.
- Viking culture.
- Scandinavian medieval architecture.
- Nordic folklore.
- Dark fantasy creatures.
- Ancient runic magic.

The visual direction must feel like a dark,
atmospheric Viking fantasy world.

### Camera and Perspective

- Strict top-down 2D perspective.
- No isometric perspective.
- No side-view character sprites.
- Consistent object orientation.
- Consistent lighting and shadows.

### Art Style

- High-detail hand-painted 2D game art.
- Dark Nordic fantasy atmosphere.
- Detailed materials and textures.
- Strong recognizable silhouettes.
- Professional indie game quality.

### Environment

Use Nordic environments:
- Snow-covered forests.
- Frozen lakes and rivers.
- Rocky mountains.
- Viking settlements.
- Wooden longhouses.
- Ancient stone circles.
- Burial mounds.
- Ruined fortresses.
- Cursed forests.

### Materials

Preferred materials:
- Dark aged wood.
- Weathered iron.
- Steel.
- Leather.
- Fur.
- Stone.
- Snow and ice.
- Bone.
- Ancient carved runestones.

### Color Palette

- Deep navy and charcoal.
- Cold grey.
- Muted pine green.
- Snow white.
- Dark blood red.
- Warm fire orange.
- Rune cyan and turquoise.
- Muted antique gold.

### Enemies

Preferred enemy designs:
- Draugr.
- Viking Berserkers.
- Undead warriors.
- Frost Wolves.
- Trolls.
- Rune Witches.
- Frost Giants.
- Jotunn bosses.

### Towers

Preferred tower designs:
- Viking Archer Towers.
- Ballista Towers.
- Rune Towers.
- Frost Shrines.
- Fire Braziers.
- Seidr Towers.

Tower designs should combine Nordic architecture,
wood, stone, iron and magical runes.

### Visual Restrictions

- No generic medieval European castle aesthetic.
- No bright cartoon fantasy.
- No sci-fi elements.
- No modern weapons.
- No random mixture of historical cultures.
- No inconsistent perspectives.
- No pixel art.
- No generic fantasy assets that conflict
  with Nordic visual identity.

All newly generated assets must follow
the established Nordic Dark Fantasy direction.

### Walk animation assets

- Разводить кадры walk нужно не только положением ног.
- В соседних кадрах должны заметно меняться корпус, высота тела, плечи, руки, оружие, голова и вторичные элементы вроде плаща.
- Крайние фазы шага должны иметь разные силуэты, а стопы должны оставаться на общей линии земли.
- Перед подключением sheet проверять читаемость полного цикла в маленьком игровом размере.


# Command for test in python
D:\python\python.exe main.py

## Project context

- Genre: Tower Defense
- Dimension: 2D
- Language: Python
- Engine: Custom
- Architecture: Mixed
- Rendering technology: To be investigated

## Core rules

1. Respect existing architecture.
2. Never assume a third-party engine.
3. Never force ECS or OOP.
4. Do not replace rendering technology without approval.
5. Separate gameplay logic from rendering.
6. Keep game balance configurable.
7. Prefer small and reversible changes.
8. Avoid unnecessary dependencies.

## Agent responsibilities

- Game Director: project coordination.
- Game Designer: gameplay specifications.
- Engine Architect: engine architecture.
- Gameplay Engineer: implementation.
- QA Reviewer: independent verification.

## Task workflow

1. Analyze the request, existing project context, constraints and affected areas.
2. Identify the required checks and turn the work into concrete steps.
3. Enrich the task with relevant information found in the project.
4. Delegate independent work to subagents when useful, with clear scope and ownership.
5. Review each subagent's report and verify its changes and reported results.
6. Integrate the work, perform the necessary checks and report the outcome and remaining limitations.

For small tasks, implement directly. For major decisions that require user approval,
prepare a concrete proposal before requesting it.

## Python conventions

- Follow existing Python version.
- Follow existing formatting and linting.
- Use existing dependencies.
- Avoid unnecessary abstractions.
- Profile before optimizing.

## Token efficiency

- Read only relevant files.
- Do not scan the whole project repeatedly.
- Use concise agent reports.
- Avoid duplicate investigations.
- Maximum three parallel subagents.
- Do not repeat existing documentation.

## Documentation

Keep these documents updated:

- docs/ENGINE_PROFILE.md
- docs/GAME_DESIGN.md
- docs/GAME_ARCHITECTURE.md
- docs/GAME_BALANCE.md
- docs/ROADMAP.md
- docs/DECISIONS.md

## Communication

Respond in Russian.
Explain important decisions.
Report blockers.
Never claim unverified results.
