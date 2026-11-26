"""The left panel's default layout (8.01), and the one-time update that brings a
Stage 7 setup to it. No tkinter here, so the tests can check it on its own.

The default, top to bottom: Find (stashed), View, Overlays on selected hex
(stashed), Layers, Scales (10.11), Grid, Icons, Tags, Tag priority (stashed). Stashed
sections show as their buttons at the top of the left panel and unstash into their
place in this order.

The first time Stage 8 starts, this order and these stashes replace whatever Stage 7
saved; the settings record that it ran ("layout_updates"), so the user's own changes
afterwards are kept. The first time Stage 10 starts, Scales goes right after Layers in
the saved order, once. View > Reset Panel Layout puts the default back at any time.
"""

DEFAULT_SECTION_ORDER = ["Find", "View", "Overlays on selected hex", "Layers", "Scales",
                         "Grid", "Icons", "Tags", "Tag priority"]
DEFAULT_STASHED_SECTIONS = ["Find", "Overlays on selected hex", "Tag priority"]

SECTION_PREFIX = "section:"
STAGE8_LAYOUT = "stage8-left-panel"   # its name in the settings' "layout_updates"
SCALES_SECTION = "stage10-scales-section"   # Scales after Layers, once (10.11)


def section_key(title):
    """The stash and pop-out key of a left-panel section."""
    return SECTION_PREFIX + title


def with_default_section_stashes(stashed):
    """`stashed` (keys, oldest first) with its sections replaced by the default
    stashed ones; the other panels stashed (hover window, Hex details, Find bar...)
    keep their places."""
    others = [k for k in stashed if isinstance(k, str) and not k.startswith(SECTION_PREFIX)]
    return others + [section_key(t) for t in DEFAULT_STASHED_SECTIONS]


def with_scales(order):
    """A saved section order with Scales right after Layers (at the end without
    Layers); one that has Scales already is left as it is."""
    order = [t for t in order if isinstance(t, str)] if isinstance(order, list) else []
    if "Scales" in order:
        return order
    at = order.index("Layers") + 1 if "Layers" in order else len(order)
    return order[:at] + ["Scales"] + order[at:]


def run_layout_updates(settings):
    """Apply the Stage 8 order and stashes once, over what an earlier version saved
    (a new setup gets them the same way), then put Scales after Layers once (10.11).
    Returns True when either ran."""
    done = settings.get("layout_updates")
    done = [k for k in done if isinstance(k, str)] if isinstance(done, list) else []
    ran = False
    if STAGE8_LAYOUT not in done:
        stashed = settings.get("stashed")
        settings.set("section_order", list(DEFAULT_SECTION_ORDER))
        settings.set("stashed", with_default_section_stashes(
            stashed if isinstance(stashed, list) else []))
        done.append(STAGE8_LAYOUT)
        ran = True
    if SCALES_SECTION not in done:
        settings.set("section_order", with_scales(settings.get("section_order")))
        done.append(SCALES_SECTION)
        ran = True
    if ran:
        settings.set("layout_updates", done)
    return ran
