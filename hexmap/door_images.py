"""Image layers' requests (Stage 14b, built by Gemini; 14.01 made this file and its
hook-ups).

The picked image's handles and crop mode, and File > Import Image..., as the old
screen's (`hexmap/legacy_ui/image_handles.py`, `layers_panel.py`'s place box,
`app.import_image`), run by the engine (`images.py`, the image functions of `model.py`).
`OPS` maps a request's name to fn(engine, screen, args), as `door_tools.OPS` does; it is
merged into `door.OPS`. Empty until Gemini builds it.
"""

OPS = {}
