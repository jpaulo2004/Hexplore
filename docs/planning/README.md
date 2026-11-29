# Planning docs

How Hexplore (Hex Map) is planned and built: a director chat plans each stage with the user and writes a brief, and a developer chat builds it in small, tested steps. These are the planning docs from that work, copied from the Claude project.

The docs still in use live in the Claude project (`claude/director-handoff.md`, `claude/standing-rules.md`, the latest stage's hand-off, the current future list, `claude/decisions-to-review.md`, `claude/parked-tasks.md` and the others the director hand-off lists). The copies of `director-handoff.md`, `standing-rules.md`, `parked-tasks.md` and `system-icons.md` here are from 2026-11-23 and are not kept up to date.

Archived here on 2026-11-29, when the project was cleared (the code itself is this repo's history: Stages 8, 9, 10 and 11 are commits):

- `stage-1-handoff.md` to `stage-10-handoff.md`: each finished stage's hand-off. Stage 11's stays in the project until Stage 12 is built.
- `stage-7-progress.md` to `stage-11-progress.md`: the developers' step logs.
- `stage-8-prompt.md` to `stage-11-prompt.md`: the briefs.
- `stage-8-future-list.md` to `stage-11-future-list.md`: the user's requests behind each brief, word for word, with their answers. `stage-9-future-list.md` holds the fog of war's sight cases and equations (sections 5 to 10, the latest in 10b) and the Orthodox and Southpaw key tables (4a).
- `swatch-patterns/`: the swatch patterns as drawn for Stage 11 (`overworld.json`, `underground.json`, and `render.py`, which builds a zip of SVGs and previews with `resvg_py` 0.5.0). The app's own copies are in `hexmap/pattern_data/`.

The Stage 3 to 7 code bundles were not kept: Stage 8's commit holds everything they built.
