"""Find's requests (Stage 14b, built by Gemini; 14.01 made this file and its hook-ups).

Find hexes by name, notes, fields and tags, as the old screen's Find section and Find bar
do (`hexmap/legacy_ui/find_panel.py`, `overlay_column.FindBar`, `Document.search`).
`OPS` maps a request's name to fn(engine, screen, args), as `door_tools.OPS` does; it is
merged into `door.OPS`. Empty until Gemini builds Find.
"""

OPS = {}
