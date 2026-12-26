"""The player layer (16.04): tokens and their positions on the map, plus the module's
chat history, explored hexes and player-made characters. Stored under its own top-level
key in map.json ("player_layer") so older builds keep it untouched."""

import copy

from .icons import Icon


def new_token_id():
    import uuid
    return f"tok_{uuid.uuid4().hex[:12]}"


class Token:
    """One token on the map: name, owners, icon/picture look, position (Level, Scale, hex),
    and whether it is hidden from players."""

    KNOWN = ("id", "name", "owners", "everyone", "look", "level", "scale", "h", "hidden")

    def __init__(self, id, name, icon, level, scale, h, owners=(), everyone=True,
                 hidden=False, extra=None):
        self.id = str(id)
        self.name = str(name or "").strip() or "Token"
        self.icon = icon.copy() if isinstance(icon, Icon) else Icon(shape="star")
        self.level = str(level)
        self.scale = int(scale)
        self.h = (int(h[0]), int(h[1]))
        self.owners = list(dict.fromkeys(str(o) for o in (owners or ()) if o))
        self.everyone = bool(everyone)
        self.hidden = bool(hidden)
        self.extra = dict(extra or {})

    def copy(self):
        return Token(
            self.id, self.name, self.icon.copy(), self.level, self.scale, self.h,
            list(self.owners), self.everyone, self.hidden, copy.deepcopy(self.extra),
        )

    def to_dict(self):
        d = {
            "id": self.id,
            "name": self.name,
            "owners": list(self.owners),
            "everyone": bool(self.everyone),
            "look": self.icon.to_dict(),
            "level": self.level,
            "scale": self.scale,
            "h": [self.h[0], self.h[1]],
        }
        if self.hidden:
            d["hidden"] = True
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict):
            return None
        tid = d.get("id") or new_token_id()
        look = d.get("look")
        icon = Icon.from_dict(look) if isinstance(look, dict) else Icon(shape="star")
        raw_h = d.get("h") or [0, 0]
        h = (int(raw_h[0]), int(raw_h[1]))
        owners = d.get("owners") if isinstance(d.get("owners"), list) else []
        everyone = bool(d.get("everyone", not owners))
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        return cls(
            id=tid,
            name=d.get("name") or "Token",
            icon=icon,
            level=d.get("level") or "surface",
            scale=int(d.get("scale", 0)),
            h=h,
            owners=owners,
            everyone=everyone,
            hidden=bool(d.get("hidden", False)),
            extra=extra,
        )


class PlayerLayer:
    """Everything saved on the player layer of a map."""

    KNOWN = ("tokens", "chat", "explored", "characters")

    def __init__(self, tokens=(), chat=(), explored=None, characters=None, extra=None):
        self.tokens = [t.copy() for t in tokens]
        self.chat = copy.deepcopy(list(chat or ()))
        self.explored = copy.deepcopy(dict(explored or {}))
        self.characters = copy.deepcopy(dict(characters or {}))
        self.extra = copy.deepcopy(dict(extra or {}))

    def copy(self):
        return PlayerLayer(self.tokens, self.chat, self.explored, self.characters, self.extra)

    def is_empty(self):
        return not (self.tokens or self.chat or self.explored or self.characters or self.extra)

    def token(self, tid):
        return next((t for t in self.tokens if t.id == tid), None)

    def tokens_on(self, level, scale):
        return [t for t in self.tokens if t.level == level and t.scale == scale]

    def tokens_at(self, level, scale, h):
        h = (int(h[0]), int(h[1]))
        return [t for t in self.tokens if t.level == level and t.scale == scale and t.h == h]

    def to_dict(self):
        d = {}
        if self.tokens:
            d["tokens"] = [t.to_dict() for t in self.tokens]
        if self.chat:
            d["chat"] = copy.deepcopy(self.chat)
        if self.explored:
            d["explored"] = copy.deepcopy(self.explored)
        if self.characters:
            d["characters"] = copy.deepcopy(self.characters)
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict):
            return cls()
        tokens = []
        for raw in d.get("tokens") or ():
            tok = Token.from_dict(raw)
            if tok is not None:
                tokens.append(tok)
        chat = d.get("chat") if isinstance(d.get("chat"), list) else []
        explored = d.get("explored") if isinstance(d.get("explored"), dict) else {}
        characters = d.get("characters") if isinstance(d.get("characters"), dict) else {}
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        return cls(tokens=tokens, chat=chat, explored=explored, characters=characters, extra=extra)
