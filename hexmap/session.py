"""The DM's files for the engine (12.01): the tag library, palettes, icon and route
palettes, rules, themes and settings in `user_data/`, loaded and saved as the old
screen's `HexMapApp` does (its __init__ and _load_library), without tkinter. Both
screens share these files (standing rules section 5).

During the rebuild the old screen keeps its own copy of this loading; when it goes
(end of Stage 15) this is the only one.
"""

import os

from . import storage
from .library_update import pending as pending_library_updates
from .library_update import run_updates as run_library_updates
from .model import Document, starter_library
from .naming import update_saved_template
from .panel_layout import run_layout_updates
from .photos import PhotoStore
from .settings import (Settings, icon_library_path, icon_palettes_path, library_path,
                       palette_library_path, path_styles_path, photos_dir,
                       route_palettes_path, rule_library_path, run_view_updates, themes_path)
from .shortcuts import run_shortcut_updates
from .themes import run_theme_update


class UserFiles:
    """Everything in user_data the engine reads and writes, and the Document made from
    it. `notice` holds warnings to show once (a damaged library and the like)."""

    def __init__(self, settings=None):
        self.settings = settings or Settings()
        s = self.settings
        run_layout_updates(s)
        run_theme_update(s)
        run_view_updates(s)
        run_shortcut_updates(s)
        self.library = storage.LibraryFile(library_path())
        self.icon_palette_file = storage.IconPaletteFile(icon_palettes_path(),
                                                         icon_library_path())
        self.palette_library = storage.PaletteLibraryFile(palette_library_path())
        tags, notice = self._load_library()
        icon_palettes, icon_notice, write_icons = self.icon_palette_file.load()
        palettes, palette_notice = self.palette_library.load()
        self.route_palette_file = storage.RoutePaletteFile(route_palettes_path(),
                                                           path_styles_path())
        route_palettes, style_notice, write_routes = self.route_palette_file.load()
        self.rule_library_file = storage.RuleLibraryFile(rule_library_path())
        self.rule_library, rule_notice = self.rule_library_file.load()
        self.theme_file = storage.ThemeFile(themes_path())
        self.user_themes, theme_notice = self.theme_file.load()
        self.notice = "\n\n".join(n for n in (notice, icon_notice, palette_notice,
                                                style_notice, rule_notice, theme_notice) if n)
        self.doc = doc = Document(tags, icon_palettes, palettes, route_palettes)
        if write_icons:
            self.save_icon_palettes()
        if write_routes:
            self.save_route_palettes()
        if doc.drop_removed_tags(yours=True):
            self.save_palette_library()
            self.save_icon_palettes()
            self.save_route_palettes()
        doc.hide_around = not s.get("show_around")
        doc.images_other_scales = bool(s.get("images_other_scales"))
        marker = s.get("link_marker")
        if isinstance(marker, dict):
            doc.link_marker.update(marker)
        update_saved_template(s)
        if s.get("placeholder"):
            doc.set_global_naming(s.get("placeholder"))
        self.photo_store = PhotoStore(photos_dir(), lambda: doc.assets)

    def _load_library(self):
        existed = os.path.exists(self.library.path)
        try:
            tags, notice = self.library.load()
        except OSError as exc:
            return starter_library(), (f"The tag library could not be saved ({exc}). Changes to "
                                       "library tags won't be kept after you close the app.")
        done = list(self.settings.get("library_updates") or [])
        if existed and notice is None and pending_library_updates(done):
            try:
                tags, ran = run_library_updates(tags, done, self.library.path)
                self.library.save(tags)
            except OSError as exc:
                return tags, (f"The tag library could not be updated for this version ({exc}). "
                              "It will be tried again next time.")
            done += ran
        else:
            done += pending_library_updates(done)
        self.settings.set("library_updates", done)
        self.settings.save()
        return tags, notice

    # ------------------------------------------------------------ saving yours
    def save_library(self):
        try:
            self.library.save(self.doc.library_tags_for_save())
        except OSError:
            pass

    def save_icon_palettes(self):
        try:
            self.icon_palette_file.save(self.doc.global_icon_palettes_for_save())
        except OSError:
            pass

    def save_palette_library(self):
        try:
            self.palette_library.save(self.doc.global_palettes_for_save())
        except OSError:
            pass

    def save_route_palettes(self):
        try:
            self.route_palette_file.save(self.doc.global_route_palettes_for_save())
        except OSError:
            pass

    def save_after(self, change):
        """Save whichever of your files a change touched, as the old screen's
        _on_doc_change does."""
        if change.library:
            self.save_library()
        if change.palettes:
            self.save_palette_library()
        if change.icon_palettes:
            self.save_icon_palettes()
        if change.route_palettes:
            self.save_route_palettes()
