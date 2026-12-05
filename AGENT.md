# PROJECT: 2D TOWER DEFENSE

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

### Small tasks
Implement directly without spawning agents.

### Medium tasks
Consult one relevant specialist if needed.

### Complex tasks
1. Analyze the task.
2. Delegate independent investigations.
3. Consolidate findings.
4. Create implementation plan.
5. Obtain approval for major decisions.
6. Implement.
7. Test.
8. Review.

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