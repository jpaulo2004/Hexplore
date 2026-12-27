"""Help menu requests (15.02): Controls, Auto-tag Rule Syntax, Install Pillow,
Show Warnings Again, and About."""

import os
import sys
import time

from . import addons, deps
from .rule_text import SYNTAX_HELP
from .shortcuts import Shortcuts, controls_text


def op_controls(engine, screen, args):
    sc = Shortcuts(engine.settings.get("shortcuts"), engine.settings.get("shortcut_layout"))
    return {"title": "Controls", "text": controls_text(sc, mac=sys.platform == "darwin")}


def op_syntax(engine, screen, args):
    return {"title": "Auto-tag rule syntax", "text": SYNTAX_HELP}


def op_pillow(engine, screen, args):
    if deps.pillow_available():
        v = deps.pillow_version()
        return {"installed": True, "version": v, "title": "Pillow",
                "text": f"Pillow is already installed ({v})."}
    return {"installed": False}


def op_warnings(engine, screen, args):
    engine.set_setting("dont_ask", [])
    return {"note": "Questions you chose not to see will be asked again."}


def op_about(engine, screen, args):
    folder = os.path.dirname(engine.files.library.path)
    return {
        "title": "About",
        "text": (
            "Hexplore\n\n"
            "Make hex maps for worldbuilding, hex crawls and board games.\n\n"
            "Coordinates use the axial / cube system (q, r, s with q + r + s = 0).\n"
            "Offset coordinates use odd-r for pointy-top and odd-q for flat-top grids.\n\n"
            f"Your tag library and settings are kept in:\n{folder}"
        ),
    }


def op_online_info(engine, screen, args):
    return addons.install_info()


def op_online_install(engine, screen, args):
    try:
        addons.install_online()
    except addons.OnlineInstallError as exc:
        return {"ok": False, "error": str(exc)}
    installed = addons.is_installed()
    engine._online_installed = (installed, time.monotonic())
    return {"ok": True, "installed": installed}


def op_online_remove(engine, screen, args):
    addons.remove_online()
    installed = addons.is_installed()
    engine._online_installed = (installed, time.monotonic())
    return {"ok": True, "installed": installed}


OPS = {
    "help.controls": op_controls,
    "help.syntax": op_syntax,
    "help.pillow": op_pillow,
    "help.warnings": op_warnings,
    "help.about": op_about,
    "help.online.info": op_online_info,
    "help.online.install": op_online_install,
    "help.online.remove": op_online_remove,
}
