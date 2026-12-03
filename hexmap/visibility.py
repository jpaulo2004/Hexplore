"""What a person may see: decided here, in one place (12.01). No tkinter here.

Every snapshot and change the engine sends a screen is built through the Sight of that
screen's person, so the player view (after the rebuild) adds its rules here and never
needs a second way of sending things (`claude/online-play-notes.md` sections 6 and 10:
players are never sent what they may not see, and hidden things are rebuilt, not just
deleted). In Stage 12 the only person is the DM, who sees everything.
"""

DM = "dm"


class Person:
    """Someone with a screen: an id, the name others see, and a role (DM only, for now)."""

    def __init__(self, id, name, role=DM):
        self.id, self.name, self.role = id, name, role

    def __repr__(self):
        return f"Person({self.id!r})"


THE_DM = Person(DM, "DM")


class Sight:
    """What one person may see. Builders of looks, routes and the rest ask it before
    putting anything in a message."""

    def __init__(self, person):
        self.person = person

    @property
    def everything(self):
        """True when nothing is held back (the DM)."""
        return self.person.role == DM

    def hex(self, sheet_key, h):
        """Whether hex h of the sheet `sheet_key` (level, scale, focus) may be shown."""
        return self.everything


def sight_for(person):
    return Sight(person)
