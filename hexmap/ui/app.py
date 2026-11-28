"""The main window: menus, toolbar, side panels, map and status bar."""

import math
import os
import subprocess
import sys
import webbrowser
import zipfile
import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser, filedialog, messagebox, ttk

from .. import deps, storage
from ..photos import (PHOTO_TYPES, SPECIAL_NAMES, PhotoFill, PhotoStore, fill_color,
                      import_photo, is_special)
from ..hexmath import (FREEFORM, HARD_MAX_DIM, MAX_DIM, MAX_RADIUS, SHAPES, axial_to_offset,
                       hex_distance, hex_to_pixel)
from ..images import UNIT, fit_place, import_image
from ..icon_palettes import DEFAULT_STAMP_ICON
from ..icons import Icon
from ..model import (EDIT_CLEAR, EDIT_ICON_PALETTES, EDIT_ICONS, EDIT_LEVELS, EDIT_LIBRARY,
                     EDIT_PALETTES, EDIT_PATH_STYLES, LINK_IN, LINK_OUT,
                     MARKER_DEFAULT, Document, EditBlocked, GridSpec, Selection, format_field_value,
                     starter_library)
from ..modes import (ANNOTATE, LABELS, ORDER, PAINT, SHOWCASE, allows, blocked_message,
                     command_allowed, next_mode, startup_mode)
from ..route_palettes import DEFAULT_STYLE
from ..rule_text import SYNTAX_HELP
from ..palettes import SPECIAL_SWATCHES
from ..path_draw import MISSING_STYLE
from ..render import COORD_MODES, LINK_MARK, LevelFills
from ..sheets import sheet_key
from .. import pattern_draw
from ..shortcuts import (COMMANDS, GROUPS, LAYOUT_NAMES, RESERVED, Shortcuts, display,
                         event_spec, run_shortcut_updates, split as split_spec)
from ..library_update import pending as pending_library_updates
from ..library_update import run_updates as run_library_updates
from ..panel_layout import (DEFAULT_SECTION_ORDER, DEFAULT_STASHED_SECTIONS, SECTION_PREFIX,
                            run_layout_updates, section_key)
from ..themes import BUILTIN_THEMES, DEFAULT_THEME, run_theme_update
from ..settings import (Settings, icon_library_path, icon_palettes_path, themes_path,
                        library_path, palette_library_path, path_styles_path, photos_dir,
                        route_palettes_path, rule_library_path, run_view_updates)
from ..shadows import ShadowSettings
from . import theme
from .annotate_toolbar import SELECT_HINT, AnnotateToolbar
from .breadcrumb import Breadcrumb
from .details import SPLIT_WIDTH, DetailsForm, DetailsWindow, is_url
from .dialogs import (ConfirmDialog, MarkerDialog, NoticeDialog, PillowInstallDialog,
                      StringDialog, ask_save_changes)
from .export_dialog import ExportDialog, export_choices, export_hex_size
from .find_panel import FindPanel
from .fullscreen import FullScreen
from .icon_editor import HexSession, IconEditor, ValueSession
from .icon_palette_dialog import (DraftPaletteIconSession, IconPaletteManager, IconTagsDialog,
                                  PaletteIconSession, set_icon_tags)
from .icon_panel import IconPanel
from .icon_strip import IconStrip, draw_icon_thumb, icon_text
from .erase_legend import EraseLegend
from .move_tool import MoveBar
from .path_tool import PathBar, style_text
from .path_styles import RoutePalettesWindow, new_style, style_menu
from .link_tool import LinkBar
from .fit import fit_panel
from .layers_panel import LayersPanel
from .scales_panel import ScalesPanel
from .shading_panel import ShadingWindow, picker_keys as light_keys
from .theme_editor import ThemesWindow
from .level_control import LevelControl
from .mode_widgets import ModeSwitch, Toast
from .overlay_column import OverlayPanels
from .palette_dialog import DraftSwatchSession, PaletteManager
from .photo_cache import PhotoCache
from .image_tiles import ImageTiles
from .swatch_strip import SwatchStrip, draw_special, special_color, swatch_text
from .icon_images import APP_ICON_SIZES, ICON_DIR, scale_of
from .smooth import hex_image
from .map_view import MAX_SIZE, MIN_SIZE, TOOL_HINTS, TOOL_NAMES, TOOLS, MapView
from .tag_panel import PriorityPanel, TagPanel
from ..colors import LINE, NEIGH, RANGE
from .theme import IS_MAC
from ..naming import update_saved_template
from .naming_dialog import NamingDialog
from .rules_window import RulesWindow
from .shortcuts_window import ShortcutsWindow
from .drag_reorder import DragReorder, merged_order
from .floating import STASH_TIP
from .hover import ROUTE_KINDS, SECTIONS as HOVER_SECTIONS, HoverPanel
from .dpi import MonitorScale
from .place import center_window, parse_geometry, screen_area
from .popout import PopOut
from .stash import Stash
from .symbols import SymbolButton
from .tips import SECTION_TIPS, TOOLBAR_TIPS, apply_tips, install_fallback, tip
from .widgets import (Description, Divider, FitText, Section, SidePanel, SwatchCache, Tooltip,
                      legend_hex, take_typing)

APP_TITLE = "Hexplore"
# The Overlays section's checkboxes' tooltips (9.06).
OVERLAY_TIPS = {"Neighbors": "Outline the six hexes around the selected hex",
                "Line to cursor": "Draw the hexes in a line from the selected hex to the pointer",
                "Range": "Shade the hexes within reach of the selected hex"}
# The side panels' widths in design pixels (8.02): their dividers set them; these are
# the defaults (about the panels' natural widths in Stage 7) and the limits.
PANEL_WIDTHS = {"left": 345, "right": 305}
# The narrowest each panel goes (10.12): where every section still shows everything
# (text and rows of buttons wrap, fit.py). Measured with DejaVu Sans at 100%: 170 left
# (the View and Grid sections' rows), 150 right (the fields' boxes); about 15% more for
# wider fonts.
MIN_PANEL_WIDTHS = {"left": 200, "right": 180}
MAX_PANEL_WIDTH = 1200
MIN_MAP_WIDTH = 240   # what dragging a divider leaves the map, at least
HOVER = "Hover"       # the docked hover window's section in the left panel (8.03)
# What the user reads for a tag's state where it differs from its id (10.02).
STATE_WORDS = {"path": "route"}
RANGE_MODES = ("Steps", "By movement")
MOD = "Command" if IS_MAC else "Control"
ACC = "Cmd" if IS_MAC else "Ctrl"
ALT = "Option" if IS_MAC else "Alt"
TEXT_CLASSES = ("TSpinbox", "TEntry", "TCombobox", "Entry", "Spinbox", "Text")
# Shortcut commands that keep the names modes.command_allowed() knows them by.
_MODE_NAMES = {"file.new": "new", "file.open": "open", "file.save": "save",
               "file.save_as": "save_as", "file.export": "export", "edit.undo": "undo",
               "edit.redo": "redo", "find.focus": "find"}
# Commands that open a window: not from Showcase, which is full screen and view-only.
_DIALOG_COMMANDS = ("edit.placeholder", "edit.rules", "edit.palettes", "edit.icon_palettes",
                    "edit.shortcuts")
# What the other windows (hex details, icon editor, palettes) pass on to the app.
_WINDOW_COMMANDS = frozenset(_MODE_NAMES)


def works_in_text(spec):
    """Whether a key reaches the shortcuts while you type in a text box: only Ctrl/Cmd
    combinations (not Ctrl+Alt, which is AltGr on Windows) and the function keys."""
    mods, key = split_spec(spec)
    return ("Ctrl" in mods and "Alt" not in mods) or (key[:1] == "F" and key[1:].isdigit())


POPOUT_TIP = ("Pop out: its own window, floating over the map or anywhere else; "
              "closing it puts it back here")
# The symbol on each left-panel section's stash button (7.27).
SECTION_SYMBOLS = {"Layers": "layers", "Scales": "scales", "Grid": "grid", "View": "view",
                   "Overlays on selected hex": "overlays", "Tags": "tags",
                   "Tag priority": "priority", "Icons": "icons", "Find": "find"}


class HexMapApp:
    def __init__(self, root, settings=None, library_file=None):
        self.root = root
        self.is_mac = IS_MAC
        self.mode = PAINT
        self._showcase_from = PAINT   # the mode Esc goes back to from Showcase
        try:
            self.ui_scale = max(1.0, root.winfo_fpixels("1i") / 96.0)
        except tk.TclError:
            self.ui_scale = 1.0
        self.settings = settings or Settings()
        Description.default_app = self   # descriptions in dialogs keep their folds (9.07)
        # The Stage 8 left-panel order and stashes, once (8.01); read by the panels below.
        run_layout_updates(self.settings)
        run_theme_update(self.settings)   # Color No. 216-190-216 for Classic's look, once
        run_view_updates(self.settings)   # Elevation Shading on, once (11.12)
        self.platform = "mac" if IS_MAC else ("win" if sys.platform.startswith("win") else "x11")
        # The one-time key updates (9.02, 10.01).
        run_shortcut_updates(self.settings)
        self.shortcuts = Shortcuts(self.settings.get("shortcuts"),
                                   self.settings.get("shortcut_layout"))
        self.shortcuts.listeners.append(self._on_shortcuts_changed)
        self.shortcuts_window = None
        self.help_window = None
        self.syntax_window = None
        self._menu_keys = []   # (menu, index, command id): accelerators kept up to date
        self.library = library_file or storage.LibraryFile(library_path())
        self.icon_palette_file = storage.IconPaletteFile(icon_palettes_path(),
                                                         icon_library_path())
        self.palette_library = storage.PaletteLibraryFile(palette_library_path())
        tags, notice = self._load_library()
        icon_palettes, icon_notice, write_icons = self.icon_palette_file.load()
        palettes, palette_notice = self.palette_library.load()
        self.route_palette_file = storage.RoutePaletteFile(route_palettes_path(),
                                                           path_styles_path())   # 10.06
        route_palettes, style_notice, write_routes = self.route_palette_file.load()
        self.rule_library_file = storage.RuleLibraryFile(rule_library_path())
        self.rule_library, rule_notice = self.rule_library_file.load()
        self.theme_file = storage.ThemeFile(themes_path())   # your themes (10.15)
        self.user_themes, theme_notice = self.theme_file.load()
        notice = "\n\n".join(n for n in (notice, icon_notice, palette_notice, style_notice,
                                          rule_notice, theme_notice) if n)
        self.doc = Document(tags, icon_palettes, palettes, route_palettes)
        if write_icons:   # your presets just became "My icons" (8.09)
            self.save_icon_palettes()
        if write_routes:   # your Stage 9 route styles just became "My Routes" (10.06)
            self.save_route_palettes()
        # Warm and cold ocean left the starter tags (11.01): your swatches, palette icons
        # and route styles lose them too. Nothing to do once they are gone.
        if self.doc.drop_removed_tags(yours=True):
            self.save_palette_library()
            self.save_icon_palettes()
            self.save_route_palettes()
        self.doc.permits = self._permits
        self.doc.hide_around = not self.settings.get("show_around")
        self.doc.images_other_scales = bool(self.settings.get("images_other_scales"))
        marker = self.settings.get("link_marker")
        if isinstance(marker, dict):
            self.doc.link_marker.update(marker)
        update_saved_template(self.settings)   # {swatch}, once (10.05)
        if self.settings.get("placeholder"):
            self.doc.set_global_naming(self.settings.get("placeholder"))
        self.naming_dialog = None
        self.rules_window = None
        self.photo_store = PhotoStore(photos_dir(), lambda: self.doc.assets)
        self.photos = PhotoCache(self.photo_store)
        self.hover_docked = bool(self.settings.get("hover_docked"))
        self.doc.listeners.append(self._on_doc_change)
        self.selection = Selection()
        self._place = (0, None)   # the Scale on screen and the big hex it shows
        self._land_on = None      # the hex a change of Level or Scale ends on
        self.current_path = None
        self.display_name = "Untitled"
        self.details_window = None
        self.details_forms = []   # every Hex details on screen: one section order (8.05)
        self.icon_editor = None
        self.stamp_icon = DEFAULT_STAMP_ICON   # the palette icon the Icon Stamp stamps
        # What the Paintbrush applies (a color or a PhotoFill), and the swatch it came
        # from, (palette id, swatch id): painting links hexes to it, so they have its tags
        # (None for a custom color). It starts as the default palette's first swatch.
        first = self.doc.palette(self.doc.active_palette).swatches[0]
        self.current_fill = first.fill
        self.current_link = (self.doc.active_palette, first.id)
        self.palette_manager = None
        self.route_palettes_window = None   # Edit > Route Palettes... (10.07)
        self.themes_window = None   # View > Theme > Edit Themes... (10.15)
        self.shading_window = None   # View > Elevation Shading... (11.13)
        self.icon_palette_manager = None
        self._jobs = {}
        self._flash = None
        self._flash_job = None
        self._install_dialog = None
        self._title = None

        # The theme (10.13): the one picked last time, else the default.
        picked = self.theme_by_id(self.settings.get("theme")) or self.theme_by_id(DEFAULT_THEME)
        theme.use(picked)
        self._setup_window()
        self._make_vars()
        self._build_window()
        self._bind_keys()
        # Every control has a tooltip (9.06): those not given one get a short one.
        install_fallback(self.root)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        self._refresh_window()
        # On a monitor of another scale, the window is drawn again at that scale (9.19).
        self.monitor = MonitorScale(self)
        root.report_callback_exception = self._report_callback_exception
        self.map_view.canvas.focus_set()
        start = startup_mode(self.settings.get("mode"))
        if start != PAINT:
            self.set_mode(start)
        if notice:
            root.after(300, lambda: messagebox.showwarning("Tag library", notice, parent=root))

    # ------------------------------------------------------------ setup
    def px(self, n):
        return int(round(n * self.ui_scale))

    def _build_window(self):
        """The fonts, the styles and every widget of the main window, at the UI scale."""
        self.fonts = theme.setup_style(self.root, self.px)
        self.swatches = SwatchCache(self.px(14))
        self._build_ui()

    def _refresh_window(self):
        """Fill a newly built main window from the map and the settings."""
        self._sync_grid_controls()
        self.refresh_tag_panels()
        self.refresh_palette_ui()
        self.refresh_icon_palette_ui()
        self.refresh_path_strips()
        for view in (self.map_view.hover_card, self.hover_panel):
            view.set_folded(self.hover_folds)
        self.update_title()
        self._update_undo_ui()
        self._on_tool_change()
        self.update_stack(redraw=False)

    def rescale(self, scale):
        """Draw the main window at another display scale (9.19): it has moved to a
        monitor whose Windows scaling differs (dpi.MonitorScale). Tk 8.6 doesn't follow
        on its own, so the window is built again as at the start, at the new scale (see
        _draw_again). Returns whether it was drawn again."""
        scale = max(1.0, scale)
        if abs(scale - self.ui_scale) < 0.01:
            return False
        self._draw_again(scale)
        return True

    # ------------------------------------------------------------ themes (10.13)
    def all_themes(self):
        """The built-in themes, then the user's own (10.15)."""
        return list(BUILTIN_THEMES) + list(self.user_themes)

    def theme_by_id(self, theme_id):
        return next((t for t in self.all_themes() if t.id == theme_id), None)

    def set_theme(self, theme_id):
        """Switch to another theme: the main window is drawn again in its colors, the way
        a change of monitor draws it again (_draw_again), keeping the view, the layout,
        the mode, the tool, the selection and the search. Remembered in the settings.
        Windows of their own keep the colors they were opened with until they are opened
        again, but for the Elevation Shading window (11.13), drawn again in them. Returns
        whether it switched."""
        t = self.theme_by_id(theme_id)
        if t is None:
            return False
        self.settings.set("theme", t.id)
        if theme.current is not None and t.colors() == theme.current.colors():
            theme.use(t)
            self.theme_var.set(t.id)
            return False
        theme.use(t)
        self.theme_var.set(t.id)
        self._draw_again(self.ui_scale)
        self.sync_shading_window()   # drawn in the theme's colors (11.13)
        return True

    def _fill_theme_menu(self):
        tm = self.theme_menu
        tm.delete(0, "end")
        self.theme_var.set(theme.current.id)
        for i, group in enumerate((BUILTIN_THEMES, self.user_themes)):
            if i and group:
                tm.add_separator()
            for t in group:
                tm.add_radiobutton(label=t.name, value=t.id, variable=self.theme_var,
                                   command=lambda tid=t.id: self._pick_theme(tid))
        tm.add_separator()
        tm.add_command(label="Edit Themes...", command=self.open_themes_window)   # 10.15

    def open_themes_window(self):
        """View > Theme > Edit Themes... (10.15): the themes manager."""
        if self.themes_window is not None and self.themes_window.winfo_exists():
            self.themes_window.lift()
            return
        self.themes_window = ThemesWindow(self)

    def save_themes(self):
        try:
            self.theme_file.save(self.user_themes)
        except OSError as exc:
            self.flash_status(f"Could not save your themes: {exc}")

    def add_user_theme(self, t):
        self.user_themes.append(t)
        self.save_themes()

    def replace_user_theme(self, t):
        self.user_themes = [t if u.id == t.id else u for u in self.user_themes]
        self.save_themes()

    def delete_user_theme(self, theme_id):
        """Delete one of your themes; if it is in use, the default takes its place."""
        self.user_themes = [u for u in self.user_themes if u.id != theme_id]
        self.save_themes()
        if theme.current.id == theme_id:
            self.set_theme(DEFAULT_THEME)

    def _pick_theme(self, theme_id):
        """A theme picked in View > Theme: switched once the menu is closed (switching
        draws the menus again)."""
        self.root.after_idle(lambda: self.set_theme(theme_id))

    def _draw_again(self, scale):
        """Build the main window again, as at the start, at the UI scale `scale` and in
        the current theme: the px() sizes, Tk's scaling (so the fonts' point sizes), the
        styles and the icon images (kept per scale and theme). What it shows comes back:
        the map, the layout as saved in the settings (panels, sections, pop-outs,
        stashed panels), the mode, the tool, the selection, the view (the same place,
        the same size on the monitor) and the search. At another scale the window keeps
        its size on the monitor too. Windows of their own (dialogs, Palettes,
        Shortcuts...) keep theirs until they are opened again."""
        ratio = scale / self.ui_scale
        mode = self.mode
        if mode != PAINT:   # Showcase's full screen is left and entered again
            self.set_mode(PAINT)
        mv = self.map_view
        mv.cancel_gesture()
        self.doc.commit()
        # The map's point at the middle of the view, and its zoom, unless it still fits
        # itself to the window.
        view = None
        if not mv._auto_fit:
            w, h = mv.canvas.winfo_width(), mv.canvas.winfo_height()
            o = mv.view.origin
            view = ((w / 2.0 - o[0]) / mv.size, (h / 2.0 - o[1]) / mv.size, mv.size * ratio)
        find = (self.find.search_var.get(), self.find.selected_tags())
        self._save_settings()
        for job in (mv._redraw_job, mv._fit_job):
            if job is not None:
                mv.canvas.after_cancel(job)
        for w in self.root.winfo_children():
            if not isinstance(w, tk.Toplevel):
                w.destroy()
        self._menu_keys = []
        if abs(ratio - 1.0) >= 0.001:
            self.ui_scale = scale
            self.root.tk.call("tk", "scaling", scale * 96 / 72.0)
            for name in tkfont.names(self.root):   # Tk's own fonts, in points
                if name.startswith("Tk"):
                    font = tkfont.Font(root=self.root, name=name, exists=True)
                    font.configure(size=font.cget("size"))
            self._resize_window(ratio)
        self.root.configure(bg=theme.BG)
        self._build_window()
        self._refresh_window()
        if view is not None:
            mv = self.map_view
            mv._auto_fit = False
            mv.set_size(view[2])
            # The canvas is laid out next: its first <Configure> moves the view by half
            # its size, which brings that point to the middle.
            w, h = mv._canvas_size
            mv.view.origin = [w / 2.0 - view[0] * mv.size, h / 2.0 - view[1] * mv.size]
        text, tags = find
        for tid in tags:
            self.find.set_tag(tid, True)
        if text:
            self.find.search_var.set(text)
        elif tags:
            self.find.run()
        if mode != PAINT:
            self.set_mode(mode)
        self.map_view.canvas.focus_set()

    def _min_size(self):
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        return min(self.px(980), int(sw * 0.8)), min(self.px(600), int(sh * 0.8))

    def _resize_window(self, ratio):
        """The window `ratio` times its size, so it keeps its size on the new monitor,
        within that monitor (unless it is maximized, which Windows sizes itself)."""
        root = self.root
        root.minsize(*self._min_size())
        try:
            if root.state() == "zoomed":
                return
        except tk.TclError:
            pass
        geo = parse_geometry(root.geometry())
        if geo is None:
            return
        w, h, x, y = geo
        ax, ay, aw, ah = screen_area(root)
        w, h = min(aw, max(400, round(w * ratio))), min(ah, max(300, round(h * ratio)))
        x, y = max(ax, min(x, ax + aw - w)), max(ay, min(y, ay + ah - h))
        root.geometry(f"{w}x{h}+{x}+{y}")

    def _load_library(self):
        existed = os.path.exists(self.library.path)
        try:
            tags, notice = self.library.load()
        except OSError as exc:
            return starter_library(), (f"The tag library could not be saved ({exc}). Changes to "
                                       "library tags won't be kept after you close the app.")
        # One-time updates for libraries made by an earlier version (a new or reset
        # library already has the current starter tags). Recorded straight away, so a
        # crash before quitting doesn't run them twice.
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

    def _setup_window(self):
        root = self.root
        root.title(APP_TITLE)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        size = self.settings.get("window_size")
        if (isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) for v in size)):
            w, h = min(size[0], sw), min(size[1], sh)
        else:
            w = min(self.px(1440), int(sw * 0.94))
            h = min(self.px(860), int(sh * 0.9))
        root.geometry(f"{max(400, w)}x{max(300, h)}")
        root.minsize(*self._min_size())
        root.configure(bg=theme.BG)
        if self.settings.get("window_zoomed"):
            try:
                root.state("zoomed")
            except tk.TclError:  # not every Linux window manager supports it
                pass
        # The window icon at 16 to 256 pixels (9.18), so Windows needn't stretch one.
        self._icon = []
        for size in APP_ICON_SIZES:
            try:
                self._icon.append(tk.PhotoImage(master=root, file=os.path.join(
                    ICON_DIR, "png", f"app-icon-{size}.png")))
            except tk.TclError:
                pass
        if self._icon:
            root.iconphoto(True, *self._icon)

    def _make_vars(self):
        self.theme_var = tk.StringVar(value=theme.current.id)   # View > Theme (10.14)
        g = self.doc.grid
        self.shape_var = tk.StringVar(value=g.shape)
        self.orient_var = tk.StringVar(value="pointy" if g.pointy else "flat")
        self.width_var = tk.IntVar(value=g.columns)
        self.height_var = tk.IntVar(value=g.rows)
        self.radius_var = tk.IntVar(value=g.radius)
        self.size_var = tk.DoubleVar(value=math.log(30.0))
        self.tool_var = tk.StringVar(value="select")
        # A new map starts plain: no labels and no overlays until the user asks.
        self.labels_var = tk.BooleanVar(value=False)
        # Hex borders (the internal name is Stage 1's "gaps"): each mode has its own (9.16).
        self.gaps_var = tk.BooleanVar(value=self.gaps_for(PAINT))
        self.images_other_var = tk.BooleanVar(value=self.doc.images_other_scales)
        # View > Elevation Shading: drop shadows (11.12), remembered.
        self.elevation_var = tk.BooleanVar(value=bool(self.settings.get("elevation_shading")))
        # Erase's "Make inherited icons permanent?" (11.16), in both its legends.
        self.keep_inherited_var = tk.BooleanVar(
            value=bool(self.settings.get("keep_inherited_icons")))
        # The other Levels' routes and portal markers (11.04, 11.05): the Layers section's
        # boxes and the View menu's items.
        self.other_routes_var = tk.BooleanVar(value=bool(self.settings.get("other_routes")))
        self.other_portals_var = tk.BooleanVar(value=bool(self.settings.get("other_portals")))
        self.coord_mode_var = tk.StringVar(value="Axial")
        self.neigh_var = tk.BooleanVar(value=False)
        self.line_var = tk.BooleanVar(value=False)
        self.range_var = tk.BooleanVar(value=False)
        self.range_radius_var = tk.IntVar(value=2)
        self.range_mode_var = tk.StringVar(value=RANGE_MODES[0])
        self.stamp_center_var = tk.BooleanVar(value=True)
        # The Path tool (9.13): the style the next path is drawn in (kept in the
        # settings) and where it runs, which picking a style sets to the style's own.
        self.path_style = self.settings.get("path_style")
        if self.doc.path_style(self.path_style) is None:
            self.path_style = DEFAULT_STYLE
        self.path_kind_var = tk.StringVar(value=self.doc.path_style(self.path_style).placement)
        # The route palette the strip shows (10.07), picked apart from the swatch
        # palette and kept in the settings; the picked style's if it is gone.
        self.route_palette = self.settings.get("route_palette")
        if self.doc.route_palette(self.route_palette) is None:
            self.route_palette = self.doc.route_palette_of(self.path_style).id
        # The Link tool (9.15): whether the next link goes one way (kept in the settings).
        self.link_one_way_var = tk.BooleanVar(value=bool(self.settings.get("link_one_way")))
        # Find: matches stand out by dimming everything else; the outline is optional.
        self.dim_var = tk.BooleanVar(value=True)
        self.highlight_var = tk.BooleanVar(value=False)
        self.hover_visible_var = tk.BooleanVar(value=bool(self.settings.get("hover_visible")))
        # The hover window's folded sections (10.10), the same floating and docked.
        folds = self.settings.get("hover_folds")
        self.hover_folds = [k for k, _name in HOVER_SECTIONS
                            if isinstance(folds, list) and k in folds]
        # Which kinds of route its Routes fold lists (11.07): {kind: variable}.
        self.hover_route_vars = {k: tk.BooleanVar(value=bool(self.settings.get(f"hover_{k}")))
                                 for k, _label in ROUTE_KINDS}
        self.left_var = tk.BooleanVar(value=not self.settings.get("left_collapsed"))
        self.right_var = tk.BooleanVar(value=not self.settings.get("right_collapsed"))
        self.status_var = tk.StringVar()
        self.status_right_var = tk.StringVar()
        self.mode_var = tk.StringVar(value=PAINT)
        self.annotate_details_var = tk.BooleanVar(value=bool(self.settings.get("annotate_details")))
        self.auto_expand_var = tk.BooleanVar(value=bool(self.settings.get("auto_expand")))
        self.expand_max_var = tk.IntVar(value=self.expand_maximum())
        # Whether any other Level is shown (G, the View menu and the Level bar): set
        # from the map's Level eyes by update_stack.
        self.others_var = tk.BooleanVar(value=False)
        self._stack_fills = {}   # (level id, (scale, focus)) -> that Level's colors there
        self._fit_to = None      # hexes the next change of Scale fits the view to

    @staticmethod
    def _int(var, default, lo, hi):
        try:
            v = int(float(var.get()))
        except (tk.TclError, ValueError):
            v = default
        v = max(lo, min(hi, v))
        var.set(v)
        return v

    def expand_maximum(self):
        """The largest grid (columns and rows; a free-form grid's bounding box) the app
        makes, from settings: 100 unless raised."""
        try:
            v = int(self.settings.get("expand_maximum"))
        except (TypeError, ValueError):
            v = MAX_DIM
        return max(MAX_DIM, min(HARD_MAX_DIM, v))

    def range_radius(self):
        return self._int(self.range_radius_var, 2, 1, 30)

    def later(self, key, ms, fn, restart=False):
        """Run fn once after ms, however many times this is called before then. With
        restart, each call starts the wait again, so fn runs once things go quiet (the
        tag counts wait for a stroke to pause instead of running in the middle of it)."""
        if key in self._jobs:
            if not restart:
                return
            self.root.after_cancel(self._jobs.pop(key))

        def run():
            self._jobs.pop(key, None)
            fn()
        self._jobs[key] = self.root.after(ms, run)

    # ------------------------------------------------------------ layout
    def _build_ui(self):
        root = self.root
        self._build_menu()
        self._build_toolbar()
        self.top_rule = tk.Frame(root, height=1, bg=theme.BORDER)
        self.top_rule.pack(side="top", fill="x")
        self._build_statusbar()
        self.bottom_rule = tk.Frame(root, height=1, bg=theme.BORDER)
        self.bottom_rule.pack(side="bottom", fill="x")

        body = self.body = tk.Frame(root, bg=theme.BG)
        body.pack(side="top", fill="both", expand=True)
        self.left = SidePanel(body, "left", self.px, self._on_panel_toggle)
        self.left.pack(side="left", fill="y")
        # Stretched: Hex details scrolls inside itself (8.06), so it gets the whole height.
        self.right = SidePanel(body, "right", self.px, self._on_panel_toggle, stretch=True)
        self.right.pack(side="right", fill="y")
        # The side panels keep their widths whatever they show; their dividers set them.
        self.dividers = {}
        for panel in (self.left, self.right):
            panel.set_width(self._saved_panel_width(panel.side))
            self.dividers[panel.side] = Divider(
                body, self.px, lambda p=panel: self._divider_press(p),
                lambda dx, p=panel: self._divider_drag(p, dx),
                lambda p=panel: self._divider_drop(p))
        # The map, with the breadcrumb strip above it below the top Scale.
        self.map_area = tk.Frame(body, bg=theme.BG)
        self.map_area.pack(side="left", fill="both", expand=True)
        self.map_view = MapView(self.map_area, self)
        self.map_view.canvas.pack(side="top", fill="both", expand=True)
        self.crumbs = Breadcrumb(self.map_area, self)
        self.renderer = self.map_view.renderer
        self.renderer.other_routes = self.other_routes_var.get()
        self.renderer.other_portals = self.other_portals_var.get()
        self.renderer.elevation_shading = bool(self.elevation_var.get())   # 11.12
        self.renderer.shadow_settings = self.shadow_settings()
        self.renderer.bg = theme.MAP_BG   # the theme's map background (10.13)
        self.renderer.show_gaps = self.gaps_var.get()   # Paint's own (9.16)
        self.renderer.photos = self.photos
        self.image_tiles = self.renderer.image_tiles = ImageTiles(
            self.renderer, lambda name: self.doc.image_data.get(name))

        self.floaters = []         # every panel floating over the map (floating.Floater)
        self.stash = Stash(self)   # 7.27: panels put away, with buttons to bring them back
        self._setup_hover_stash()
        self.popouts = {}          # 7.28: sections and Hex details out in windows of their own
        self.sections = {}
        self._build_left(self.left.inner)
        self._setup_section_order()
        self._build_right(self.right.inner)
        self.left.set_collapsed(bool(self.settings.get("left_collapsed")))
        self.right.set_collapsed(bool(self.settings.get("right_collapsed")))

        # Floating over the map in Annotate and Showcase (placed, so hidden in Paint).
        self.toast = Toast(body, self)
        self.column = OverlayPanels(self)
        self.annotate_bar = AnnotateToolbar(body, self)
        self.level_control = LevelControl(self)
        body.bind("<Configure>", lambda e: self.annotate_bar.place(), add="+")
        self._place_right_panel()
        self._place_dividers()
        self.stash.refresh()
        for p in self.popouts.values():   # the pop-outs open last time open again
            kind = p.saved_kind()
            if kind and p.key.startswith(SECTION_PREFIX) and self.stash.is_stashed(p.key):
                p.forget()   # a stashed section comes back into the panel (10.11)
            elif kind and (p.key != "hover" or self.hover_docked):
                p.pop(kind)
        self._apply_hover_place()
        self.fit_panels()

    def _build_menu(self):
        m = tk.Menu(self.root)
        self.fullscreen = FullScreen(self.root, m)   # takes the menu bar off in Showcase
        fm = tk.Menu(m, tearoff=False)
        add = self._menu_add
        add(fm, "command", "file.new", label="New Map", command=self.new_map)
        add(fm, "command", "file.open", label="Open Map...", command=self.open_map)
        add(fm, "command", "file.save", label="Save", command=self.save)
        add(fm, "command", "file.save_as", label="Save As...", command=self.save_as)
        fm.add_separator()
        fm.add_command(label="Import Image...", command=self.import_image)
        add(fm, "command", "file.export", label="Export Image...", command=self.export_image)
        fm.add_separator()
        fm.add_command(label="Quit", command=self.quit)
        m.add_cascade(label="File", menu=fm)
        self.file_menu = fm

        em = self.edit_menu = tk.Menu(m, tearoff=False)
        add(em, "command", "edit.undo", label="Undo", command=self.undo)
        add(em, "command", "edit.redo", label="Redo", command=self.redo)
        em.add_separator()
        em.add_command(label="Clear Paint", command=self.clear_paint)
        add(em, "command", "edit.clear_selection", label="Clear Selection",
            command=self.clear_selection)
        em.add_separator()
        add(em, "command", "edit.palettes", label="Palettes...", command=self.open_palette_manager)
        add(em, "command", "edit.icon_palettes", label="Icon Palettes...",
            command=self.open_icon_palette_manager)
        add(em, "command", "edit.path_styles", label="Route Palettes...",
            command=self.open_route_palettes)
        add(em, "command", "edit.placeholder", label="Placeholder Names...",
            command=self.open_placeholder_dialog)
        add(em, "command", "edit.rules", label="Auto-tag Rules...", command=self.open_rules_editor)
        add(em, "command", "find.focus", label="Find...", command=self.focus_find)
        em.add_separator()
        add(em, "command", "edit.shortcuts", label="Shortcuts...", command=self.open_shortcuts)
        m.add_cascade(label="Edit", menu=em)

        vm = self.view_menu = tk.Menu(m, tearoff=False)
        add(vm, "command", "view.fit", label="Fit Grid to Window", command=self.fit_view)
        add(vm, "command", "view.zoom_in", label="Zoom In",
            command=lambda: self.map_view.zoom_by(1.2))
        add(vm, "command", "view.zoom_out", label="Zoom Out",
            command=lambda: self.map_view.zoom_by(1 / 1.2))
        vm.add_separator()
        add(vm, "checkbutton", "view.labels", label="Coordinate Labels", variable=self.labels_var,
            command=self._on_labels)
        for mode in COORD_MODES:
            vm.add_radiobutton(label=f"{mode} Coordinates", value=mode,
                               variable=self.coord_mode_var, command=self._on_coord_mode)
        add(vm, "checkbutton", "view.gaps", label="Hex Borders", variable=self.gaps_var,
            command=self._on_gaps)
        # The tick stays as the on/off (11.13), in step with the window's first box.
        vm.add_checkbutton(label="Elevation Shading", variable=self.elevation_var,
                           command=self._on_elevation_shading)
        vm.add_command(label="Elevation Shading...", command=self.open_shading_window)
        vm.add_checkbutton(label="Show Images on Other Scales", variable=self.images_other_var,
                           command=self._on_images_other_scales)
        add(vm, "checkbutton", "view.other_routes", label="Routes from Other Levels",
            variable=self.other_routes_var, command=self._on_other_levels)
        add(vm, "checkbutton", "view.other_portals", label="Portals from Other Levels",
            variable=self.other_portals_var, command=self._on_other_levels)
        vm.add_separator()
        vm.add_checkbutton(label="Left Panel", variable=self.left_var,
                           command=lambda: self._show_panel(self.left, self.left_var.get()))
        vm.add_checkbutton(label="Right Panel", variable=self.right_var,
                           command=lambda: self._show_panel(self.right, self.right_var.get()))
        add(vm, "checkbutton", "view.hover", label="Hover Window", variable=self.hover_visible_var,
            command=self._on_hover_visible)
        # View > Routes in the Hover Window (11.07): which routes its Routes fold lists.
        self.hover_routes_menu = hm = tk.Menu(vm, tearoff=False)
        for kind, label in ROUTE_KINDS:
            add(hm, "checkbutton", f"view.hover_{kind}", label=label,
                variable=self.hover_route_vars[kind], command=self._on_hover_routes)
        vm.add_cascade(label="Routes in the Hover Window", menu=hm)
        add(vm, "checkbutton", "level.ghost", label="Show Other Levels",
            variable=self.others_var, command=self.toggle_others)
        vm.add_command(label="Reset Panel Layout", command=self.reset_panel_layout)
        vm.add_separator()
        add(vm, "checkbutton", "view.auto_expand", label="Auto-expand Canvas",
            variable=self.auto_expand_var, command=self._on_auto_expand)
        vm.add_separator()
        # View > Theme (10.14): the built-in themes, then the user's own, the current one
        # marked; filled again each time it opens.
        self.theme_menu = tk.Menu(vm, tearoff=False, postcommand=self._fill_theme_menu)
        self._fill_theme_menu()
        vm.add_cascade(label="Theme", menu=self.theme_menu)
        m.add_cascade(label="View", menu=vm)

        mm = tk.Menu(m, tearoff=False)
        for mode in ORDER:
            add(mm, "radiobutton", f"mode.{mode}", label=LABELS[mode], value=mode,
                variable=self.mode_var, command=lambda: self.set_mode(self.mode_var.get()))
        mm.add_separator()
        add(mm, "command", "mode.next", label="Next Mode",
            command=lambda: self.set_mode(next_mode(self.mode)))
        add(mm, "command", "mode.previous", label="Previous Mode",
            command=lambda: self.set_mode(next_mode(self.mode, -1)))
        m.add_cascade(label="Mode", menu=mm)

        hm = tk.Menu(m, tearoff=False)
        hm.add_command(label="Controls", command=self.show_help)
        hm.add_command(label="Auto-tag Rule Syntax", command=self.show_rule_syntax)
        hm.add_command(label="Install Pillow...", command=self.menu_install_pillow)
        hm.add_command(label="Show Warnings Again", command=self.show_warnings_again)
        hm.add_separator()
        hm.add_command(label="About", command=self.show_about)
        m.add_cascade(label="Help", menu=hm)
        self.root.configure(menu=m)

    def _menu_add(self, menu, kind, cid, **kw):
        """Add a menu entry whose accelerator follows the shortcut for `cid`."""
        menu.add(kind, accelerator=self.shortcuts.accelerator(cid, self.is_mac), **kw)
        self._menu_keys.append((menu, menu.index("end"), cid))

    def shortcut_text(self, cid):
        """The keys for a command as shown in tooltips: "W or 2"."""
        return self.shortcuts.label(cid, self.is_mac)

    def tip(self, cid, text):
        """Tooltip text: "Swatch Tool (2)", or just the text when it has no key."""
        keys = self.shortcut_text(cid)
        return f"{text} ({keys})" if keys else text

    def _build_toolbar(self):
        px = self.px
        # One row (9.03): the modes, the tools, a divider, the current tool's options, and
        # Undo, Redo and Clear paint at the far right.
        self.toolbar = ttk.Frame(self.root, style="Toolbar.TFrame", padding=(px(8), px(8)))
        self.toolbar.pack(side="top", fill="x")
        bar = self.tools_row = ttk.Frame(self.toolbar, style="Toolbar.TFrame")
        bar.pack(side="top", fill="x")

        # Right side first so it keeps its space when the window is narrow.
        ttk.Button(bar, text="Clear paint", command=self.clear_paint, takefocus=0,
                   style="Bar.TButton").pack(side="right")
        self.redo_btn = ttk.Button(bar, text="Redo", command=self.redo, takefocus=0,
                                   style="Bar.TButton")
        self.redo_btn.pack(side="right", padx=(0, px(6)))
        Tooltip(self.redo_btn, lambda: self.tip("edit.redo", "Redo"))
        self.undo_btn = ttk.Button(bar, text="Undo", command=self.undo, takefocus=0,
                                   style="Bar.TButton")
        self.undo_btn.pack(side="right", padx=(0, px(6)))
        Tooltip(self.undo_btn, lambda: self.tip("edit.undo", "Undo"))

        self.mode_switch = ModeSwitch(bar, self)
        self.mode_switch.pack(side="left")
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=px(6))
        self.tool_buttons = {}
        for key, label in TOOLS:
            b = ttk.Radiobutton(bar, text=label, value=key, variable=self.tool_var,
                                style="Toolbutton", command=self._on_tool_change, takefocus=0)
            b.pack(side="left", padx=1)
            self.tool_buttons[key] = b
            b.tooltip = Tooltip(b, lambda k=key: self.tip(f"tool.{k}", TOOL_NAMES[k]))

        # The current tool's options, between the tools and Undo (9.03): every tool has
        # its own row, which `_sync_tool_options` swaps in. Packed last, so it is what
        # gets narrower when the window is: its strip takes the room left, and scrolls.
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=px(6))
        opts = self.tool_options = ttk.Frame(bar, style="Toolbar.TFrame")
        opts.pack(side="left", fill="x", expand=True)
        self.option_rows = {}
        big = px(26)

        # Select has no palette or colors (9.03), just what a click does.
        self.option_rows["select"] = FitText(opts, SELECT_HINT, self.fonts.small, theme.TOOLBAR)

        colors = self.option_rows["colors"] = ttk.Frame(opts, style="Toolbar.TFrame")
        self.palette_var = tk.StringVar()
        self.palette_cb = ttk.Combobox(colors, textvariable=self.palette_var, state="readonly",
                                       width=11, takefocus=0)   # narrower for one row (9.03)
        self.palette_cb.pack(side="left", padx=(0, px(6)))
        self.palette_cb.bind("<<ComboboxSelected>>", self._on_palette_pick)
        self.current_swatch = tk.Canvas(colors, width=big, height=big, bg=theme.TOOLBAR,
                                        highlightthickness=0, bd=0)
        self.current_swatch.pack(side="right", padx=(px(6), 0))
        ttk.Button(colors, text="Custom...", command=self.choose_color, takefocus=0,
                   style="Bar.TButton").pack(side="right", padx=(px(6), 0))
        # Each item names itself in the status bar and, since 9.06, in a tooltip too.
        self.strip = SwatchStrip(colors, self, tooltips=True, on_add=self.new_swatch)
        self.strip.pack(side="left")
        self._palette_ids = []

        icons = self.option_rows["icons"] = ttk.Frame(opts, style="Toolbar.TFrame")
        self.icon_palette_var = tk.StringVar()
        self.icon_palette_cb = ttk.Combobox(icons, textvariable=self.icon_palette_var,
                                            state="readonly", width=11, takefocus=0)
        self.icon_palette_cb.pack(side="left", padx=(0, px(6)))
        self.icon_palette_cb.bind("<<ComboboxSelected>>", self._on_icon_palette_pick)
        self.current_icon = tk.Canvas(icons, width=big, height=big, bg=theme.TOOLBAR,
                                      highlightthickness=0, bd=0)
        self.current_icon.pack(side="right", padx=(px(6), 0))
        self.icon_strip = IconStrip(icons, self, tooltips=True, on_add=self.new_palette_icon)
        self.icon_strip.pack(side="left")
        self._icon_palette_ids = []

        # Erase's row shows what a click takes with the keys held now (8.12); the Move
        # tool's, what the drop will do (8.14).
        self.option_rows["erase"] = self.erase_legend = EraseLegend(opts, self)
        self.option_rows["move"] = self.move_bar = MoveBar(opts, self)
        self.option_rows["path"] = self.path_bar = PathBar(opts, self)
        self.option_rows["link"] = self.link_bar = LinkBar(opts, self)
        self._shown_options = None
        # Tooltips (9.06): the dropdowns, the current color and icon, and the rest by text.
        tip(self.palette_cb, "The palette the strip shows; Edit palettes... is at the end "
                             "of the list")
        tip(self.icon_palette_cb, "The icon palette the strip shows; Edit icon palettes... "
                                  "is at the end of the list")
        tip(self.current_swatch, "The color the Swatch Tool paints with")
        tip(self.current_icon, "The icon the Icon Tool stamps")
        apply_tips(self.toolbar, TOOLBAR_TIPS, self)

    # Which options row each tool shows (9.03). A tool without one shows none.
    TOOL_ROWS = {"select": "select", "paint": "colors", "stamp": "icons", "move": "move",
                 "erase": "erase", "path": "path", "link": "link"}

    def _build_statusbar(self):
        px = self.px
        sb = self.statusbar = ttk.Frame(self.root, style="Toolbar.TFrame", padding=(px(14), px(4)))
        sb.pack(side="bottom", fill="x")
        ttk.Label(sb, textvariable=self.status_right_var, style="Status.TLabel").pack(side="right")
        ttk.Label(sb, textvariable=self.status_var, style="Status.TLabel").pack(side="left")

    def _section(self, parent, title):
        collapsed = title in (self.settings.get("collapsed_sections") or [])
        key = "section:" + title

        def tools(header):
            self._panel_tools(header, key)
        # Made in the body and packed into the panel, so it can move (see Section).
        sec = Section(parent, title, self.px, collapsed, host=self.body, tools=tools)
        self.sections[title] = sec
        self.left.body.members.append(sec.frame)
        self.popouts[key] = PopOut(self, key, title, sec.frame,
                                   lambda: self._undock_section(title),
                                   lambda: self._dock_section(title),
                                   self.left.inner.winfo_reqwidth)
        self.stash.add(key, title, SECTION_SYMBOLS.get(title, ""), (PAINT,),
                       lambda: self._stash_section(title), lambda: self._unstash_section(title))
        return sec.body

    def _stash_section(self, title):
        """A left-panel section goes into the stash (7.27). A popped-out one goes back
        into the panel first (10.11), so it is never left floating out of sight."""
        pop = self.popouts[section_key(title)]
        if pop.kind:
            pop.close()
        self.sections[title].frame.pack_forget()

    def _unstash_section(self, title):
        """Back from the stash: always into its place in the left panel, never floating
        (10.11). Until then a section stashed while popped out came back popped out, as
        the user's Overlays on selected hex did; it floats only from its pop-out button."""
        pop = self.popouts[section_key(title)]
        if pop.kind:
            pop.close()
        self._show_section(title)

    def _panel_tools(self, header, key):
        """The stash and pop-out buttons at the right of a panel's header."""
        SymbolButton(header, self.px, "stash", lambda: self.stash.stash(key), STASH_TIP,
                     bg=theme.PANEL).pack(side="right")
        SymbolButton(header, self.px, "popout", lambda: self.popouts[key].pop(), POPOUT_TIP,
                     bg=theme.PANEL).pack(side="right", padx=(0, self.px(2)))

    def _undock_section(self, title):
        sec = self.sections[title]
        sec.frame.pack_forget()
        sec.out_of_panel(True)

    def _dock_section(self, title):
        self.sections[title].out_of_panel(False)
        if not self.stash.is_stashed(self._stash_key(title)):
            self._show_section(title)

    def _stash_key(self, title):
        """A section's stash and pop-out key: the docked hover window keeps its own."""
        return "hover" if title == HOVER else section_key(title)

    def _show_section(self, title):
        """Put a section back in the left panel, in its place in the order."""
        docked = self.docked_sections()
        self._pack_sections([t for t in self.section_order if t in docked or t == title])

    # ------------------------------------------------------------ section order (7.26)
    def _setup_section_order(self):
        """Drag a left-panel section's header up or down to move it. The order is
        remembered; a section the saved order doesn't know keeps its own place."""
        order = self.section_order = merged_order(self.settings.get("section_order"),
                                                  self._default_section_order())
        for t in order:
            self.sections[t].frame.pack_forget()
        self._pack_sections([t for t in order if not self.stash.is_stashed(self._stash_key(t))])
        inner = self.left.inner

        def extents():
            top = inner.winfo_rooty()
            return [(t, f.winfo_rooty() - top, f.winfo_rooty() - top + f.winfo_height())
                    for t, f in ((t, self.sections[t].frame) for t in self.docked_sections())]
        # The hover section is dragged like the rest while it is docked (8.03).
        handles = [w for sec in set(self.sections.values()) | {self.hover_section}
                   for w in sec.handles()]
        self.section_drag = DragReorder(inner, extents, self.move_section, px=self.px,
                                        order=self.docked_sections, handles=handles,
                                        line_parent=self.body, view=self.left.body,
                                        scroll=self.left.body.scroll)

    def _default_section_order(self):
        """DEFAULT_SECTION_ORDER, and any section it doesn't name after it; the docked
        hover window goes in at the very top."""
        top = [HOVER] if HOVER in self.sections else []
        return (top + [t for t in DEFAULT_SECTION_ORDER if t in self.sections]
                + [t for t in self.sections if t not in DEFAULT_SECTION_ORDER + top])

    def reset_panel_layout(self):
        """View > Reset Panel Layout (8.01): the left panel's default order, stashes and
        open sections, pop-outs back in their panels, every floating panel (the hover
        window and Annotate's toolbar too) at its default place, and the side panels at
        their default widths."""
        for p in self.popouts.values():
            p.close()
            p.geometry = None
        self.undock_hover()   # the hover window floats by default (8.03)
        for f in self.floaters:
            f.reset()
        self.map_view.hover_card.reset()
        self.annotate_bar.reset()
        self.section_order = self._default_section_order()
        for title, sec in self.sections.items():
            if sec.collapsed:
                sec.toggle()
            self.stash.unstash(section_key(title))
        for title in DEFAULT_STASHED_SECTIONS:   # their buttons in the default order too
            self.stash.stash(section_key(title), quiet=True)
        self._pack_sections([t for t in self.section_order
                             if not self.stash.is_stashed(section_key(t))])
        self.settings.set("section_order", list(self.section_order))
        self.settings.set("floating", {})
        self.settings.set("popouts", {})
        for panel in (self.left, self.right):   # the widths their dividers set (8.02)
            self.settings.set(panel.side + "_width", None)
            panel.set_width(self._saved_panel_width(panel.side))
        self.left.body.scroll_to_top()
        self.flash_status("The panels are back in their default places.")

    def docked_sections(self):
        """The sections in the left panel, top first."""
        slaves = set(self.left.inner.pack_slaves())
        return [t for t in self.section_order
                if t in self.sections and self.sections[t].frame in slaves]

    def _pack_sections(self, titles):
        for t in titles:
            self.sections[t].frame.pack_forget()
        for t in titles:
            self.sections[t].frame.pack(in_=self.left.inner, fill="x")

    def move_section(self, title, index):
        """Put a section at `index` among the sections in the left panel."""
        docked = self.docked_sections()
        docked.remove(title)
        docked.insert(index, title)
        # Sections out of the panel keep their places among the rest.
        new = iter(docked)
        self.section_order = [next(new) if t in docked else t for t in self.section_order]
        self._pack_sections(docked)
        self.settings.set("section_order", list(self.section_order))

    def _build_left(self, side):
        px = self.px
        pad = px(3)
        self._build_hover_section(side)

        self.layers_panel = LayersPanel(self._section(side, "Layers"), self)
        self.layers_panel.refresh()
        # Scales: a section of its own, right after Layers (10.11).
        self.scales_panel = ScalesPanel(self._section(side, "Scales"), self)
        self.scales_panel.refresh()

        g = self._section(side, "Grid")
        g.columnconfigure(1, weight=1)
        ttk.Label(g, text="Shape").grid(row=0, column=0, sticky="w", pady=pad, padx=(0, px(12)))
        cb = ttk.Combobox(g, textvariable=self.shape_var, values=SHAPES, state="readonly",
                          width=15)
        cb.grid(row=0, column=1, sticky="ew", pady=pad)
        cb.bind("<<ComboboxSelected>>", self._on_shape_change)
        tip(cb, "The grid's outline: a rectangle, a hexagon, a triangle...")
        ttk.Label(g, text="Orientation").grid(row=1, column=0, sticky="w", pady=pad,
                                              padx=(0, px(12)))
        of = ttk.Frame(g)
        of.grid(row=1, column=1, sticky="w", pady=pad)
        b = ttk.Radiobutton(of, text="Pointy top", value="pointy", variable=self.orient_var,
                            command=self._on_orientation_change)
        b.pack(side="left")
        tip(b, "Hexes with a point at the top: rows run straight across")
        b = ttk.Radiobutton(of, text="Flat top", value="flat", variable=self.orient_var,
                            command=self._on_orientation_change)
        b.pack(side="left", padx=(px(8), 0))
        tip(b, "Hexes with a flat top: columns run straight down")

        def spin(row, label, var, lo, hi):
            lbl = ttk.Label(g, text=label)
            lbl.grid(row=row, column=0, sticky="w", pady=pad, padx=(0, px(12)))
            sp = ttk.Spinbox(g, from_=lo, to=hi, textvariable=var, width=6,
                             command=self._on_grid_param)
            sp.grid(row=row, column=1, sticky="w", pady=pad)
            for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
                sp.bind(ev, self._on_grid_param)
            tip(sp, f"The grid's {label.lower()}: type a number, or click the arrows")
            return lbl, sp

        top = self.expand_maximum()
        self.cols_label, self.spin_w = spin(2, "Columns", self.width_var, 1, top)
        self.rows_label, self.spin_h = spin(3, "Rows", self.height_var, 1, top)
        self.radius_label, self.spin_r = spin(4, "Radius", self.radius_var, 0, MAX_RADIUS)
        b = ttk.Checkbutton(g, text="Auto-expand when painting near the edge",
                            variable=self.auto_expand_var, command=self._on_auto_expand)
        b.grid(row=5, column=0, columnspan=2, sticky="w", pady=pad)
        tip(b, "Grow the map when a stroke reaches its edge{key:view.auto_expand}", self)
        ttk.Label(g, text="Expand maximum").grid(row=6, column=0, sticky="w", pady=pad,
                                                 padx=(0, px(12)))
        sp = ttk.Spinbox(g, from_=MAX_DIM, to=HARD_MAX_DIM, increment=10,
                         textvariable=self.expand_max_var, width=6,
                         command=self._on_expand_max)
        sp.grid(row=6, column=1, sticky="w", pady=pad)
        for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
            sp.bind(ev, self._on_expand_max)
        tip(sp, "The most columns and rows auto-expand grows the map to")
        self.expand_note = ttk.Label(g, text="", style="Warn.TLabel", wraplength=px(250),
                                     justify="left")
        self.expand_note.grid(row=7, column=0, columnspan=2, sticky="w")
        self._update_expand_note()

        v = self._section(side, "View")
        v.columnconfigure(1, weight=1)
        ttk.Label(v, text="Hex size").grid(row=0, column=0, sticky="w", pady=pad, padx=(0, px(12)))
        b = ttk.Scale(v, from_=math.log(MIN_SIZE), to=math.log(MAX_SIZE), variable=self.size_var,
                      orient="horizontal", command=self._on_size_slider)
        b.grid(row=0, column=1, sticky="ew", pady=pad)
        tip(b, "Zoom: how big the hexes are on screen (the wheel zooms too)")
        self.size_label = ttk.Label(v, text="", style="Muted.TLabel", width=6, anchor="e")
        self.size_label.grid(row=0, column=2, sticky="e", padx=(px(6), 0))
        b = ttk.Checkbutton(v, text="Labels", variable=self.labels_var, command=self._on_labels)
        b.grid(row=1, column=0, sticky="w", pady=pad)
        tip(b, "Show coordinate labels on the hexes{key:view.labels}", self)
        mode_cb = ttk.Combobox(v, textvariable=self.coord_mode_var, values=COORD_MODES,
                               state="readonly", width=10)
        mode_cb.grid(row=1, column=1, columnspan=2, sticky="ew", pady=pad)
        mode_cb.bind("<<ComboboxSelected>>", self._on_coord_mode)
        tip(mode_cb, "How the labels write coordinates")
        # The same setting as View > Hex Borders (S1-26), the mode's own (9.16).
        self.gaps_check = ttk.Checkbutton(v, text="Hex borders", variable=self.gaps_var,
                                          command=self._on_gaps)
        self.gaps_check.grid(row=2, column=0, columnspan=3, sticky="w", pady=pad)
        tip(self.gaps_check, "Thin lines between the hexes; Paint, Annotate and Showcase each "
                             "keep their own{key:view.gaps}", self)
        # The same setting as View > Show Images on Other Scales (8.16).
        b = ttk.Checkbutton(v, text="Show images on other Scales",
                            variable=self.images_other_var,
                            command=self._on_images_other_scales)
        b.grid(row=3, column=0, columnspan=3, sticky="w", pady=pad)
        tip(b, "Show image layers on every Scale, or only on the one they were added on")
        b = ttk.Button(v, text="Fit grid to window", command=self.fit_view)
        b.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(px(6), 0))
        tip(b, "Fit the whole grid in the window{key:view.fit}", self)

        o = self._section(side, "Overlays on selected hex")
        o.columnconfigure(1, weight=1)
        rows = ((NEIGH, "Neighbors", self.neigh_var), (LINE, "Line to cursor", self.line_var),
                (RANGE, "Range", self.range_var))
        for i, (color, text, var) in enumerate(rows):
            legend_hex(o, color, px(16)).grid(row=i, column=0, padx=(0, px(8)), pady=pad)
            b = ttk.Checkbutton(o, text=text, variable=var, command=self._sync_overlays)
            b.grid(row=i, column=1, sticky="w", pady=pad)
            tip(b, OVERLAY_TIPS[text])
        spin_range = ttk.Spinbox(o, from_=1, to=30, textvariable=self.range_radius_var, width=4,
                                 command=self._on_range_radius)
        spin_range.grid(row=2, column=2, sticky="e", pady=pad)
        tip(spin_range, "How far Range reaches")
        for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
            spin_range.bind(ev, self._on_range_radius)
        # Range counts steps, or movement points spent entering hexes (their costs).
        mode_cb = ttk.Combobox(o, textvariable=self.range_mode_var, values=RANGE_MODES,
                               state="readonly", width=13)
        mode_cb.grid(row=3, column=1, columnspan=2, sticky="w", pady=pad)
        mode_cb.bind("<<ComboboxSelected>>", self._on_range_mode)
        tip(mode_cb, "Range counts steps, or the movement points spent entering hexes")
        # The Default move cost box is parked for the Multiplayer update (11.02): By
        # movement uses the map's saved default cost (1 unless an older version set it).

        self.tag_panel = TagPanel(self._section(side, "Tags"), self)
        self.priority_panel = PriorityPanel(self._section(side, "Tag priority"), self)
        self.icon_panel = IconPanel(self._section(side, "Icons"), self)
        self.find = FindPanel(self._section(side, "Find"), self)
        for title in ("Layers", "Scales", "Tags", "Tag priority", "Icons"):   # 9.06, 10.11
            apply_tips(self.sections[title].body, SECTION_TIPS[title], self)

    # ------------------------------------------------------------ docked hover window (8.03)
    def _build_hover_section(self, side):
        """The hover window docked in the left panel: a section like the others (it
        folds, is dragged by its header, stashes and pops out), in the panel only while
        docked. It shares the hover window's stash key ("hover"), so View > Hover Window
        and the stash button work the same docked or floating."""
        collapsed = HOVER in (self.settings.get("collapsed_sections") or [])

        def tools(header):
            self._panel_tools(header, "hover")
            SymbolButton(header, self.px, "undock", self.undock_hover,
                         "Float it over the map again", bg=theme.PANEL).pack(
                side="right", padx=(0, self.px(2)))
        sec = self.hover_section = Section(side, HOVER, self.px, collapsed, host=self.body,
                                           tools=tools)
        sec.frame.pack_forget()
        self.left.body.members.append(sec.frame)
        self.hover_panel = HoverPanel(sec.body, self.fonts, self.px, self.follow_link,
                                      self.toggle_hover_fold)
        self.popouts["hover"] = PopOut(self, "hover", HOVER, sec.frame,
                                       lambda: self._undock_section(HOVER),
                                       lambda: self._dock_section(HOVER),
                                       self.left.inner.winfo_reqwidth)
        if self.hover_docked:
            self.sections[HOVER] = sec

    def dock_hover(self):
        """Put the hover window in the left panel, at the very top (above Find)."""
        if self.hover_docked or self.mode != PAINT:
            return
        self.hover_docked = True
        self.settings.set("hover_docked", True)
        self.sections[HOVER] = self.hover_section
        self.section_order = [HOVER] + [t for t in self.section_order if t != HOVER]
        self.settings.set("section_order", list(self.section_order))
        if self.left.collapsed:
            self._show_panel(self.left, True)
        self._apply_hover_place()
        self.left.body.scroll_to_top()
        self.flash_status("The hover window is at the top of the left panel; the arrow in "
                          "its header floats it over the map again.")

    def undock_hover(self):
        """Float the hover window over the map again, at its last floating place."""
        if not self.hover_docked:
            return
        self.popouts["hover"].close()
        self.hover_docked = False
        self.settings.set("hover_docked", False)
        self.sections.pop(HOVER, None)
        self.hover_section.frame.pack_forget()
        self.section_order = [t for t in self.section_order if t != HOVER]
        self.settings.set("section_order", list(self.section_order))
        self._apply_hover_place()

    def _apply_hover_place(self):
        """Show the hover window where it lives: in the left panel (or popped out from
        it) while docked in Paint, floating over the map otherwise (Annotate and
        Showcase have no left panel); nowhere while stashed."""
        shown = not self.stash.is_stashed("hover")
        in_panel = self.hover_docked and self.mode == PAINT
        card = self.map_view.hover_card
        card.show_dock(self.mode == PAINT)
        card.set_visible(shown and not in_panel)
        pop = self.popouts["hover"]
        if pop.kind:
            pop.refresh()
        elif self.hover_docked and shown:
            if self.hover_section.frame.winfo_manager() != "pack":
                self._show_section(HOVER)
        else:
            self.hover_section.frame.pack_forget()
        self.update_hover_card()

    def _build_right(self, side):
        px = self.px
        head = self.details_head = ttk.Frame(side)
        head.pack(fill="x", pady=(px(12), px(6)))
        self._panel_tools(head, "details")   # before the title, which wraps (10.12)
        title = ttk.Label(head, text="HEX DETAILS", style="Header.TLabel")
        title.pack(side="left")
        title.wraps_in_row = True
        self.details = DetailsForm(side, self)
        self.details.pack(fill="both", expand=True)
        # Hex details is one panel to stash: Paint's right panel and Annotate's floating one.
        self.stash.add("details", "Hex details", "details", (PAINT, ANNOTATE),
                       self._details_stash_changed, self._details_stash_changed)
        # The right panel itself pops out (its frame is made in the body).
        # It starts wide enough to show the notes at the side (8.06).
        self.popouts["details"] = PopOut(
            self, "details", "Hex details", self.right, self._undock_details, self._dock_details,
            lambda: max(self.right.winfo_reqwidth(), self.px(SPLIT_WIDTH + 40)), tall=True)

    def _undock_details(self):
        self.right.pack_forget()
        self._place_dividers()
        self.right.out_of_panel(True)
        self.details_head.pack_forget()   # the pop-out's header names it

    def _dock_details(self):
        self.details_head.pack(fill="x", pady=(self.px(12), self.px(6)), before=self.details)
        self.right.out_of_panel(False)
        self._place_right_panel()

    def _details_stash_changed(self):
        pop = self.popouts["details"]
        if pop.kind:
            pop.refresh()
        else:
            self._place_right_panel()
        self.right_var.set(not self.right.collapsed and not self.stash.is_stashed("details"))
        self.column.relayout()

    def _place_right_panel(self):
        """The right panel is in Paint's layout unless Hex details is stashed or out."""
        pop = self.popouts.get("details")
        if pop is not None and pop.kind:
            return
        if self.mode == PAINT and not self.stash.is_stashed("details"):
            self.right.pack(side="right", fill="y", before=self.map_area)
        else:
            self.right.pack_forget()
        self._place_dividers()

    # ------------------------------------------------------------ panel widths (8.02)
    def fit_panels(self):
        """Side panels never hide anything (10.12): their text wraps and their rows of
        buttons wrap (fit.fit_panel). Run again for widgets made later (it leaves the
        ones already done)."""
        fit_panel([self.left.column, self.right.column] + list(self.left.body.members),
                  self.px(4))

    def _saved_panel_width(self, side):
        default = PANEL_WIDTHS[side]
        try:
            w = int(self.settings.get(side + "_width"))
        except (TypeError, ValueError):
            w = default
        return self.px(max(MIN_PANEL_WIDTHS[side], min(MAX_PANEL_WIDTH, w)))

    def _place_dividers(self):
        """A divider stands beside each side panel that is open in the window. Packed
        after the panels, so each sits between its panel and the map."""
        if not hasattr(self, "dividers"):
            return
        for side, div in self.dividers.items():
            div.pack_forget()
        for side, div in self.dividers.items():
            panel = self.left if side == "left" else self.right
            if panel.winfo_manager() == "pack" and not panel.collapsed:
                div.pack(side=side, fill="y", before=self.map_area)

    def _divider_press(self, panel):
        self._divider_from = panel.width()

    def _divider_drag(self, panel, dx):
        """Drag the divider: the panel widens or narrows, the map takes the rest, and
        the window keeps its size. The map keeps at least MIN_MAP_WIDTH."""
        other = self.right if panel is self.left else self.left
        room = self.body.winfo_width() - self.px(MIN_MAP_WIDTH) - sum(
            d.winfo_width() for d in self.dividers.values() if d.winfo_manager())
        if other.winfo_manager() == "pack":
            room -= other.winfo_width()
        room -= panel.winfo_width() - panel.width()   # its strip and border
        want = self._divider_from + (dx if panel is self.left else -dx)
        panel.set_width(max(self.px(MIN_PANEL_WIDTHS[panel.side]), min(room, want)))

    def _divider_drop(self, panel):
        self.settings.set(panel.side + "_width", round(panel.width() / self.ui_scale))

    def _setup_hover_stash(self):
        """The hover window is stashed exactly while it is hidden (View > Hover Window)."""
        stash, var = self.stash, self.hover_visible_var
        if not var.get() and not stash.is_stashed("hover"):
            stash.stashed.append("hover")
        if stash.is_stashed("hover"):
            var.set(False)
            self.map_view.hover_card.set_visible(False)
        stash.add("hover", "Hover window", "hover", (PAINT, ANNOTATE, SHOWCASE),
                  lambda: self._set_hover(False), lambda: self._set_hover(True))

    def _set_hover(self, shown):
        self.hover_visible_var.set(shown)
        if hasattr(self, "hover_section"):
            self._apply_hover_place()
        else:   # while the window is being built
            self.map_view.hover_card.set_visible(shown)

    # ------------------------------------------------------------ keys
    def _bind_keys(self):
        # One handler for every main-window key, so shortcuts can change while the app
        # runs. Bound on the window, it runs after a text box has handled the key.
        self.root.bind("<Key>", self._on_key)
        # Holding a modifier key recolors the hover outline (what Erase would take).
        self.root.bind("<Key>", lambda e: self.map_view.modifier_key(e, True), add="+")
        self.root.bind("<KeyRelease>", lambda e: self.map_view.modifier_key(e, False))

    def bind_shortcuts(self, widget):
        """Let the Ctrl/Cmd shortcuts work in another window, or in a text widget whose
        built-in bindings (Ctrl+O inserts a line) would otherwise act on them first."""
        widget.bind("<Key>", self._on_window_key, add="+")

    def _on_window_key(self, e):
        spec = event_spec(e.keysym, e.state, self.platform, e.char)
        cid = self.shortcuts.lookup(spec)
        if cid is None or not works_in_text(spec) or split_spec(spec)[1][:1] == "F":
            return None
        try:
            main = e.widget.winfo_toplevel() is self.root
        except (AttributeError, tk.TclError):
            main = False
        if not main and cid not in _WINDOW_COMMANDS:
            return None
        return self.run_command(cid)

    def _on_key(self, e):
        # Enter and Esc belong to crop mode while it is on (11.11): keep the crop, or
        # put back the one it began with.
        crop = self.map_view.handles
        if crop.crop is not None and e.keysym in ("Return", "KP_Enter", "Escape"):
            try:
                ours = e.widget.winfo_toplevel() is self.root
            except (AttributeError, tk.TclError):
                ours = False
            if ours:
                crop.finish_crop(keep=e.keysym != "Escape")
                return "break"
        spec = event_spec(e.keysym, e.state, self.platform, e.char)
        cid = self.shortcuts.lookup(spec, tool=self.map_view.tool())
        if cid is None:
            return None
        try:
            cls = e.widget.winfo_class()
        except (AttributeError, tk.TclError):
            cls = ""
        # A letter typed in a text box is text, and Tab moves to the next box there.
        if cls in TEXT_CLASSES and not works_in_text(spec):
            return None
        return self.run_command(cid)

    def run_command(self, cid):
        """Run a shortcut's command the way its key does. Returns "break", so Tk's own
        handling of the key (Tab moving the focus) doesn't also run."""
        if cid.startswith("tool."):
            tool = cid[5:]
            if self.mode == SHOWCASE:
                if tool != "select":
                    self.explain_blocked(None)
                return "break"
            self.tool_var.set(tool)
            self._on_tool_change()
            return "break"
        name = _MODE_NAMES.get(cid)
        if name is not None and not command_allowed(self.mode, name):
            if name in ("undo", "redo"):
                self.explain_blocked(None)
            else:
                self.flash_status("File commands are back when you leave Showcase "
                                  f"({self.shortcut_text('edit.clear_selection') or 'Esc'}).")
            return "break"
        if cid in _DIALOG_COMMANDS and self.mode == SHOWCASE:
            self.explain_blocked(None)
            return "break"
        mv = self.map_view
        step = self.px(60)
        actions = {
            "view.fit": self.fit_view,
            "view.zoom_in": lambda: mv.zoom_by(1.2),
            "view.zoom_out": lambda: mv.zoom_by(1 / 1.2),
            "view.labels": self.toggle_labels,
            "view.gaps": self.toggle_gaps,
            "view.pan_left": lambda: mv.pan_by(step, 0),
            "view.pan_right": lambda: mv.pan_by(-step, 0),
            "view.pan_up": lambda: mv.pan_by(0, step),
            "view.pan_down": lambda: mv.pan_by(0, -step),
            "view.hover": self.toggle_hover_window,
            "view.auto_expand": self.toggle_auto_expand,
            "view.other_routes": lambda: self._toggle_var(self.other_routes_var,
                                                          self._on_other_levels),
            "view.other_portals": lambda: self._toggle_var(self.other_portals_var,
                                                           self._on_other_levels),
            **{f"view.hover_{kind}": (lambda v=self.hover_route_vars[kind]:
                                      self._toggle_var(v, self._on_hover_routes))
               for kind, _label in ROUTE_KINDS},
            "level.down": lambda: self.step_level(1),
            "level.up": lambda: self.step_level(-1),
            "level.ghost": self.toggle_others,
            "scale.up": self.scale_up,
            "scale.dive": self.dive_selected,
            "mode.paint": lambda: self.set_mode(PAINT),
            "mode.annotate": lambda: self.set_mode(ANNOTATE),
            "mode.showcase": lambda: self.set_mode(SHOWCASE),
            "mode.next": lambda: self.set_mode(next_mode(self.mode)),
            "mode.previous": lambda: self.set_mode(next_mode(self.mode, -1)),
            "find.focus": self.focus_find,
            "file.new": self.new_map,
            "file.open": self.open_map,
            "file.save": self.save,
            "file.save_as": self.save_as,
            "file.export": self.export_image,
            "edit.undo": self.undo,
            "edit.redo": self.redo,
            "edit.clear_selection": self.escape,
            "edit.placeholder": self.open_placeholder_dialog,
            "edit.rules": self.open_rules_editor,
            "edit.palettes": self.open_palette_manager,
            "edit.icon_palettes": self.open_icon_palette_manager,
            "edit.path_styles": self.open_route_palettes,
            "edit.shortcuts": self.open_shortcuts,
        }
        actions[cid]()
        return "break"

    # ------------------------------------------------------------ levels
    def show_level(self, lid):
        self.doc.show_level(lid)
        self._level_note()

    def step_level(self, delta):
        """Z / X: down or up one Level (works in every mode: it only changes the view)."""
        self.map_view.cancel_gesture()
        if self.doc.step_level(delta) is None:
            if len(self.doc.levels) == 1:
                self.flash_status("This map has one Level. Add more in the Layers section.")
            else:
                self.flash_status("Already on the bottom Level." if delta > 0 else
                                  "Already on the top Level.")
            return
        self._level_note()

    def _level_note(self):
        if self.level_control.visible:
            return   # the floating Level bar already names it
        doc = self.doc
        lv = doc.level(doc.sheet.level)
        self.flash_status(f"Level: {lv.name} ({doc.level_index(lv.id) + 1} of "
                          f"{len(doc.levels)}, top first)")

    # ------------------------------------------------------------ scales
    def dive_at(self, h):
        """Alt+click: the next smaller Scale at hex h (any mode: it changes the view, not
        the map). Below the base it shows h's small hexes and those around; the base
        and the Scales above it are shown whole, with the view on h's small hexes."""
        doc = self.doc
        if h is None or h not in doc.view_set:
            return
        if doc.sheet.scale >= doc.bottom_scale:
            self.flash_status(f"{doc.scale_name()} is the smallest Scale. Add a smaller one "
                              "in the Layers section.")
            return
        self.map_view.cancel_gesture()
        big = doc.scale_name()
        if doc.sheet.scale + 1 <= 0:
            self._fit_to = doc.small_hexes(doc.sheet.scale, h, doc.sheet.scale + 1)
        doc.dive(h)
        shown = doc.sheet.scale > 0 and not doc.hide_around
        around = ", with the hexes around it dimmed" if shown else ""
        self.flash_status(f"{doc.scale_name()}: the {big} hex ({h[0]}, {h[1]}){around}. "
                          f"{self.shortcut_text('scale.up') or 'Back up'} goes back up.")

    def dive_selected(self):
        self.dive_at(self.selection.anchor)

    def scale_up(self):
        """B: back up one Scale, with the big hex the view was in (below the base) or
        the one holding the selected hex (from a Scale shown whole) selected."""
        self.map_view.cancel_gesture()
        doc = self.doc
        if doc.sheet.scale <= doc.top_scale:
            self.flash_status("Already on the top Scale. Alt+click a hex to see it smaller.")
            return
        h = doc.sheet.focus
        anchor = self.selection.anchor
        if doc.sheet.scale <= 0 and anchor is not None:
            h = doc.owner(doc.sheet.scale, anchor)
        self._land(h, doc.scale_up)

    def _land(self, h, change):
        """Run a change of Level or Scale that should end with hex h selected and in
        the middle of the view. The map is drawn once, already there (a big map's full
        redraw is the slow part of changing Scale)."""
        self._land_on = h
        try:
            change()
        finally:
            missed, self._land_on = self._land_on, None
        if missed is not None:            # nothing changed on screen: just go there
            if h in self.doc.view_set:
                self.go_to_hex(h)
        else:
            self.selection_changed()

    def scale_up_to(self, k):
        """Go back up to Scale k (a breadcrumb was clicked)."""
        while self.doc.sheet.scale > k:
            self.scale_up()

    def set_show_around(self, on):
        """The advanced option "Show the big hexes around" (7.22): diving also shows the
        six big hexes around the one dived into, dimmed and editable, as Stage 6 did."""
        on = bool(on)
        self.settings.set("show_around", on)
        if self.doc.hide_around != (not on):
            self.doc.hide_around = not on
            if self.doc.sheet.scale > 0:   # the hexes shown change
                self.selection.retain(self.doc.view_set)
                self.map_view.fit_view(redraw=False)
                self.map_view.redraw()
                self.update_status()

    def show_scale(self, k):
        """Show Scale k from the Scales list or the breadcrumb. Going up lands as B
        does; going down to a Scale shown whole (the base or one above it) puts the
        view on the selected hex's small hexes, or on the whole Scale."""
        doc = self.doc
        if k < doc.sheet.scale:
            self.scale_up_to(k)
        elif k > doc.sheet.scale and k <= 0:
            self.map_view.cancel_gesture()
            anchor = self.selection.anchor
            if anchor is not None:
                self._fit_to = doc.small_hexes(doc.sheet.scale, anchor, k)
            doc.show_sheet(sheet_key(doc.sheet.level, k))
        elif k > doc.sheet.scale:
            self.flash_status("Alt+click a hex to see it at the next smaller Scale.")

    def level_name(self):
        """The name of the Level on screen, or "" when the map has only one."""
        doc = self.doc
        return doc.level(doc.sheet.level).name if len(doc.levels) > 1 else ""

    def toggle_others(self):
        """G: hide the other Levels shown, or bring them back (Document.toggle_other_levels)."""
        doc = self.doc
        what, lids = doc.toggle_other_levels()
        names = ", ".join(doc.level(lid).name for lid in lids)
        if what == "alone":
            self.update_stack()   # puts the menu tick and the bar's box back
            self.flash_status("This map has one Level. Add another in the Layers section "
                              "to show it here.")
        elif what == "hidden":
            self.flash_status(f"Other Levels hidden ({names}). Press again to bring them back.")
        elif what == "back":
            self.flash_status(f"Showing {names} again.")
        else:
            self.flash_status(f"Showing {names} at {doc.view_of(lids[0]).opacity}%. Set how "
                              "strongly in the Layers section.")

    def update_stack(self, redraw=True):
        """Give the renderer the stack of Levels (Document.stack): each other Level's
        fills at the Scale and place on screen, and its opacity (None when hidden).
        The fills are worked out when first needed and kept until they may have
        changed, so dragging an opacity only mixes the colors again."""
        doc, r = self.doc, self.renderer
        place = (doc.sheet.scale, doc.sheet.focus)
        stack = []
        for lid, opacity in doc.stack():
            if lid == doc.sheet.level:
                r.work_opacity = opacity
                stack.append((None, opacity))
                continue
            fills = self._stack_fills.get((lid, place))
            if fills is None:
                fills = self._stack_fills[(lid, place)] = LevelFills(
                    lambda lid=lid: doc.level_fills(lid))
            stack.append((fills, opacity))
        r.stack = stack
        r.stack_levels = [lid for lid, _opacity in doc.stack()]
        self.others_var.set(bool(doc.others_shown()))
        if redraw:
            self.renderer.refresh_all_fills()
        self.layers_panel.refresh_stack()

    def _sheet_changed(self):
        """Another Level or Scale came on screen: everything that shows hexes catches
        up. Changing Level keeps the selection (every Level shares the grid), so the
        same spot can be compared from Level to Level; changing Scale clears it and
        fits the view to the big hex dived into (or the whole map)."""
        mv, doc = self.map_view, self.doc
        mv.view.pointy = doc.pointy   # with shared rows, Scales turn 30 degrees (7.21)
        self.sync_shading_window()   # its pickers follow the orientation (11.13)
        place = (doc.sheet.scale, doc.sheet.focus)
        new_place = place != self._place
        self._place = place
        if new_place:
            self.selection.clear()
            mv.hovered = None
            self.renderer.hovered = None
            if self.details_window is not None:   # its hexes were another Scale's
                self.details_window.close()
        self.selection.retain(doc.view_set)
        if self.icon_editor is not None:
            self.icon_editor.close()
        self.renderer.around = doc.context_hexes()
        self.crumbs.refresh()
        self._stack_fills = {}   # the Level just left may have been painted
        self.update_stack(redraw=False)
        if new_place:
            self.root.update_idletasks()   # the breadcrumb strip may have changed the size
            mv.fit_view(redraw=False, hexes=self._fit_to)
        self._fit_to = None
        land, self._land_on = self._land_on, None
        if land is not None and land in doc.view_set:
            self.selection.set_many({land}, anchor=land)
            mv.center_on(land, redraw=False)
        mv.redraw()
        self.refresh_tag_panels()
        self.refresh_details()
        self._rerun_find()
        self.update_hover_card()
        self.update_status()
        self.layers_panel.refresh()
        self.scales_panel.refresh()
        self.level_control.refresh()

    def toggle_labels(self):
        if self.mode != PAINT:
            self.flash_status("Coordinate labels are hidden in Annotate and Showcase.")
            return
        self.labels_var.set(not self.labels_var.get())
        self._on_labels()

    def toggle_hover_window(self):
        self.hover_visible_var.set(not self.hover_visible_var.get())
        self._on_hover_visible()

    def escape(self):
        # Esc while dragging with the Move tool (8.14) or an image's handle (8.16).
        if self.map_view.cancel_move():
            return
        if self.map_view.link.cancel():   # the Link tool's first hex (9.15)
            self.flash_status("Portal cancelled.", ms=2000)
            return
        if self.layers_panel.image is not None and self.mode == PAINT:
            self.layers_panel.pick_image(None)   # back to the working Level
            return
        # In Showcase the first Esc clears the selection and the next one leaves.
        if self.mode == SHOWCASE and not self.selection.hexes:
            self.set_mode(self._showcase_from)
        else:
            self.clear_selection()

    def open_shortcuts(self):
        if self.shortcuts_window is not None:
            self.shortcuts_window.lift()
            self.shortcuts_window.focus_set()
            return
        self.shortcuts_window = ShortcutsWindow(self)

    def open_placeholder_dialog(self):
        """Edit > Placeholder Names... (Paint only, like the other map-wide settings)."""
        if not self._permits(EDIT_LIBRARY):
            self.explain_blocked(EDIT_LIBRARY)
            return
        if self.naming_dialog is not None:
            self.naming_dialog.lift()
            return
        self.naming_dialog = NamingDialog(self)

    def set_default_naming(self, value):
        """The placeholder template for every map, kept in settings.json."""
        self.settings.set("placeholder", value)
        self.settings.save()
        self.doc.set_global_naming(value)

    def open_rules_editor(self):
        """Edit > Auto-tag Rules... (Paint only: rules change the whole map)."""
        if not self._permits(EDIT_LIBRARY):
            self.explain_blocked(EDIT_LIBRARY)
            return
        if self.rules_window is not None:
            self.rules_window.lift()
            return
        self.rules_window = RulesWindow(self)

    def save_rule_library(self):
        try:
            self.rule_library_file.save(self.rule_library)
        except OSError as exc:
            self.flash_status(f"The rule library could not be saved ({exc}).", 6000)

    def toggle_auto_expand(self):
        self.auto_expand_var.set(not self.auto_expand_var.get())
        self._on_auto_expand()

    def _on_auto_expand(self):
        on = self.auto_expand_var.get()
        self.settings.set("auto_expand", on)
        self.settings.save()
        self.flash_status("Auto-expand is on: painting near the edge grows the map."
                          if on else "Auto-expand is off.")

    def _on_expand_max(self, event=None):
        v = self._int(self.expand_max_var, MAX_DIM, MAX_DIM, HARD_MAX_DIM)
        self.settings.set("expand_maximum", v)
        self.settings.save()
        for sp in (self.spin_w, self.spin_h):
            sp.configure(to=max(v, self.doc.grid.columns, self.doc.grid.rows))
        self._update_expand_note()

    def set_expand_maximum(self, value):
        self.expand_max_var.set(value)
        self._on_expand_max()

    def _update_expand_note(self):
        v = self.expand_maximum()
        self.expand_note.configure(
            text=f"Maps above 100 \u00d7 100 ({v} \u00d7 {v} allowed) can get slow to draw and "
                 "edit." if v > MAX_DIM else "")
        if v > MAX_DIM:
            self.expand_note.grid()
        else:
            self.expand_note.grid_remove()

    def expand_at(self, h):
        """A paint or Icon Stamp stroke reached h: grow the map if it is near the
        edge and auto-expand is on. Never in Showcase (nothing is painted there)."""
        if not self.auto_expand_var.get() or self.mode == SHOWCASE:
            return
        got = self.doc.expand_near(h, self.expand_maximum())
        if got == "limit" and not self.map_view.limit_noted():
            v = self.expand_maximum()
            self.flash_status(f"The map is at its {v} \u00d7 {v} limit, so it didn't grow. "
                              "Raise Expand maximum in the Grid section to go further.", 6000)

    def _on_shortcuts_changed(self):
        """A shortcut changed: menus follow at once (tooltips and Help read the keys
        when they appear), and the change is kept in settings.json."""
        for menu, index, cid in self._menu_keys:
            try:
                menu.entryconfigure(index, accelerator=self.shortcuts.accelerator(cid, self.is_mac))
            except tk.TclError:
                pass
        self.settings.set("shortcuts", self.shortcuts.to_settings())
        self.settings.set("shortcut_layout", self.shortcuts.layout)
        self.settings.save()
        self.icon_panel.mark_selected()   # "Icon Tool (3):"
        if self.help_window is not None:
            self.help_window.refresh()

    # ------------------------------------------------------------ modes
    def _permits(self, kind):
        """The document asks this before every edit (see modes.allows)."""
        return allows(self.mode, kind)

    def explain_blocked(self, kind):
        self.flash_status(blocked_message(self.mode, kind))

    def _report_callback_exception(self, exc, val, tb):
        # An edit the mode refuses is explained to the user instead of reported as an
        # error. The document refuses before changing anything, so nothing is lost.
        if isinstance(val, EditBlocked):
            self.explain_blocked(val.kind)
            return
        tk.Tk.report_callback_exception(self.root, exc, val, tb)

    def set_mode(self, mode):
        """Switch to Paint, Annotate or Showcase. The map itself is untouched: unsaved
        changes, the undo history, the selection and any search carry across."""
        old = self.mode
        if (mode != PAINT and self.rules_window is not None
                and not self.rules_window.close()):
            # The rules window asked "Commit these changes?" and was told Cancel.
            self.mode_var.set(old)
            return
        self.mode_var.set(mode)
        if mode == old:
            return
        self.map_view.cancel_gesture()
        self.map_view.link.cancel()
        self.doc.commit()
        self.doc.seal_history()
        if mode == SHOWCASE:
            self._showcase_from = old
        if old == SHOWCASE:
            self.fullscreen.leave()
        self.mode = mode
        self._close_windows()
        self._apply_layout()
        paint = mode == PAINT
        self.renderer.show_labels = paint and self.labels_var.get()
        self.gaps_var.set(self.gaps_for(mode))   # each mode's own (9.16)
        self.renderer.show_gaps = self.gaps_var.get()
        self.map_view.read_only = mode == SHOWCASE
        self.clear_flash()   # a message about the old mode would be stale
        self.annotate_bar.set_visible(mode == ANNOTATE)
        self.column.set_mode(mode)
        self.level_control.refresh()
        self.stash.refresh()
        for p in self.popouts.values():   # pop-outs are Paint's (7.28)
            p.refresh()
        self._apply_hover_place()   # docked in Paint, floating elsewhere (8.03)
        self.crumbs.refresh()
        if mode == SHOWCASE:
            self.fullscreen.enter()
        if paint:
            self.details.refresh()
        if self.details_window is not None and self.details_window.winfo_exists():
            self.details_window.refresh()   # its tag buttons follow the mode
        self._update_menus()
        self._update_undo_ui()
        self._on_tool_change()
        self.map_view.redraw()
        self.map_view.canvas.focus_set()
        if mode == SHOWCASE:
            keys = [(self.shortcuts.accelerator(c, self.is_mac), what) for c, what in (
                ("edit.clear_selection", "leaves"), ("mode.next", "goes to the next mode"),
                ("find.focus", "finds"))]
            self.flash_status("Showcase: " + ", ".join(f"{k} {w}" for k, w in keys if k) + ".",
                              6000)

    def set_annotate_details(self, show):
        """Show or hide Annotate's hex details panel."""
        self.annotate_details_var.set(show)
        if show:
            self.stash.unstash("details")
        self.column.show_selection()

    def _close_windows(self):
        """Close the windows the new mode doesn't allow. Showcase allows no editing
        window; Annotate keeps hex details and the icon editor but not palettes."""
        if self.mode == SHOWCASE:
            for win in (self.details_window, self.icon_editor):
                if win is not None:
                    win.close()
        if self.mode != PAINT and self.palette_manager is not None:
            self.palette_manager.close()
        if self.mode != PAINT and self.icon_palette_manager is not None:
            self.icon_palette_manager.close()
        if self.mode != PAINT and self.route_palettes_window is not None:
            self.route_palettes_window.close()
        if self.mode == SHOWCASE and self.shortcuts_window is not None:
            self.shortcuts_window.close()
        if self.mode != PAINT and self.naming_dialog is not None:
            self.naming_dialog.close()
        if self.mode != PAINT and self.rules_window is not None:
            self.rules_window.close()

    def _apply_layout(self):
        """Paint shows the toolbar, side panels and status bar; Annotate and Showcase
        give the whole window to the map. Hiding them leaves their own state (folded
        panels and sections) alone, so Paint gets them back exactly as they were."""
        for w in (self.toolbar, self.top_rule, self.statusbar, self.bottom_rule, self.left,
                  self.right):
            w.pack_forget()
        if self.mode != PAINT:
            self._place_dividers()
            return
        # Packing order decides who gets space first, so restore the original order.
        self.toolbar.pack(side="top", fill="x", before=self.body)
        self.top_rule.pack(side="top", fill="x", before=self.body)
        self.statusbar.pack(side="bottom", fill="x", before=self.body)
        self.bottom_rule.pack(side="bottom", fill="x", before=self.body)
        self.left.pack(side="left", fill="y", before=self.map_area)
        self._place_right_panel()   # it places the dividers too

    def _update_menus(self):
        """Annotate keeps the menu bar but turns off what it leaves to Paint: clearing
        all paint, palettes, and the view options it doesn't use (labels, gaps, panels)."""
        state = "normal" if self.mode == PAINT else "disabled"
        for label in ("Clear Paint", "Palettes...", "Icon Palettes...", "Placeholder Names...",
                      "Auto-tag Rules..."):
            self.edit_menu.entryconfigure(label, state=state)
        self.file_menu.entryconfigure("Import Image...", state=state)
        for label in (("Coordinate Labels", "Left Panel", "Right Panel",
                       "Reset Panel Layout") + tuple(f"{m} Coordinates" for m in COORD_MODES)):
            self.view_menu.entryconfigure(label, state=state)

    # ------------------------------------------------------------ document changes
    def _on_doc_change(self, ch):
        mv = self.map_view
        if ch.sheet and not ch.reset:
            self._sheet_changed()
        if ch.reset:   # a new or opened map starts on the top Scale
            self._place = (0, None)
            self.image_tiles.reset()
            self.renderer.around = set()
            self.crumbs.refresh()
        if ch.levels or ch.reset:
            self.layers_panel.refresh()
            self.scales_panel.refresh()
            self.level_control.refresh()
            self.later("status", 100, self.update_status)
        elif ch.images:
            self.layers_panel.refresh()
        if ch.images and not ch.reset:
            self.renderer.redraw_images()
            self.map_view.handles.draw()
        if ch.paths and not ch.reset:   # 9.13: the paths drawn again
            self.renderer.paths_changed()
        if ch.paths or ch.reset:   # the route palettes and strips (10.07)
            self.refresh_path_strips()
        if ch.route_palettes:   # 10.06: yours are kept for every map
            self.save_route_palettes()
        if (ch.paths or ch.reset) and self.route_palettes_window is not None:
            self.later("route_palettes", 20, self.route_palettes_window.refresh)
        # Other Levels' colors are worked out again when they may have changed; an eye
        # or opacity change only mixes the colors again.
        if ch.levels or ch.tags or ch.reset or ch.palettes or ch.rules:
            self._stack_fills = {}
            self.later("stack", 30, self.update_stack)
        elif ch.stack:
            self.update_stack()
        if ch.reset:
            self.selection.clear()
            mv.link.cancel()   # the Link tool's first hex was on the old map
            self._sync_grid_controls()
            mv.view.pointy = self.doc.pointy
            self.sync_shading_window()
            mv.hovered = None
            self.renderer.hovered = None
            if self.details_window is not None:
                self.details_window.close()
            if self.icon_editor is not None:
                self.icon_editor.close()
            self.refresh_tag_panels()
            self.find.clear()
            self.details.refresh()
            self.column.show_selection()
            mv.fit_view()
            self.update_status()
            if self.doc.photo_refs() and not self.photos.available:
                self.root.after(400, lambda: self.flash_status(
                    "This map uses photo fills. Install Pillow (Help > Install Pillow) to see "
                    "them; until then hexes show each photo's average color.", 9000))
            elif self.doc.images and not self.image_tiles.available:
                self.root.after(400, lambda: self.flash_status(
                    "This map has image layers. Install Pillow (Help > Install Pillow) to see "
                    "them; until then each shows as an outline.", 9000))
        else:
            if ch.grid:
                # A stroke grew the map, or undo shrank it again. Hexes keep their axial
                # coordinates, so the view stays put; only the new hexes need drawing.
                self._sync_grid_controls()
                self.selection.retain(self.doc.view_set)
                if self.renderer.stale():
                    mv.schedule_redraw(0)
                else:
                    self.renderer.add_hexes(ch.cells)
                self.later("status", 100, self.update_status)
            if ch.tags or ch.priority:
                self.renderer.refresh_all_fills(heights=True)
                self.later("tags", 30, self.refresh_tag_panels)
                self.later("details", 30, self.refresh_details)
                self.later("find", 200, self._rerun_find)
                self.later("icon_editor", 15, self._refresh_icon_editor)
                mv.set_hover(mv.hovered, force=True)
            if ch.cells:
                self.renderer.update_cells(ch.cells)
                # Looked up when they run: the window may have been built again (9.19).
                self.later("counts", 400, lambda: self.tag_panel.refresh_counts(), restart=True)
                self.later("layers", 400, lambda: self.layers_panel.refresh(), restart=True)
                self.later("status", 300, self.update_status, restart=True)
                if self.find.active:
                    self.later("find", 250, self._rerun_find, restart=True)
                if ch.cells & self._detail_targets():
                    self.later("details", 15, self.refresh_details)
                if mv.hovered in ch.cells:
                    self.update_hover_card()
                ed = self.icon_editor
                if ed is not None and isinstance(ed.session, HexSession) and ed.session.h in ch.cells:
                    self.later("icon_editor", 15, self._refresh_icon_editor)
        if ch.cells or ch.tags or ch.reset:
            self.later("movement", 40, self._movement_changed)
            if self.naming_dialog is not None:   # its preview and live example follow
                self.later("naming", 60, self._refresh_naming_dialog)
        if self.rules_window is not None and (ch.rules or ch.reset or ch.tags):
            self.later("rules_window", 30, self._refresh_rules_window)
        if ch.names and not ch.reset:
            self.later("details", 30, self.refresh_details)
            self.later("find", 200, self._rerun_find)
            self.later("icon_editor", 15, self._refresh_icon_editor)
            self.update_hover_card()
        if ch.library:
            self.save_library()
        if ch.icon_palettes:
            self.save_icon_palettes()
            self.later("icon_palettes", 20, self.refresh_icon_palette_ui)
        if ch.palettes:
            self.save_palette_library()
            self.later("palettes", 20, self.refresh_palette_ui)
        self.update_title()
        if ch.history or ch.reset:
            self._update_undo_ui()

    def _detail_targets(self):
        out = set(self.details.targets())
        if self.details_window is not None:
            out.update(self.details_window.form.targets())
        return out

    def refresh_details(self):
        if self.mode == PAINT:
            self.details.refresh()
        else:
            self.column.refresh()
        if self.details_window is not None:
            self.details_window.refresh()

    def _refresh_naming_dialog(self):
        if self.naming_dialog is not None:
            self.naming_dialog.update_preview()

    def _refresh_rules_window(self):
        if self.rules_window is not None:
            self.rules_window.on_doc_change()

    def _refresh_icon_editor(self):
        if self.icon_editor is not None:
            self.icon_editor.refresh()

    def save_icon_palettes(self):
        try:
            self.icon_palette_file.save(self.doc.global_icon_palettes_for_save())
        except OSError as exc:
            self.flash_status(f"Could not save your icon palettes: {exc}")

    def refresh_tag_panels(self):
        self.tag_panel.refresh()
        self.priority_panel.refresh()
        self.find.refresh_tags()

    def _rerun_find(self):
        if self.find.active:
            self.find.run()

    def save_library(self):
        try:
            self.library.save(self.doc.library_tags_for_save())
        except OSError as exc:
            self.flash_status(f"Could not save the tag library: {exc}")

    # ------------------------------------------------------------ selection, hover, find
    def selection_changed(self):
        self.doc.seal_history()
        self.renderer.draw_selection()
        self.renderer.draw_hover()
        if self.mode == PAINT:   # the hidden right panel catches up when Paint comes back
            self.details.refresh()
        else:
            self.column.show_selection()
        if self.naming_dialog is not None:
            self.naming_dialog.update_example()
        self.update_status()

    def clear_selection(self):
        self.selection.clear()
        self.selection_changed()

    def go_to_hex(self, h):
        self.selection.set_many({h}, anchor=h)
        self.map_view.center_on(h)
        self.selection_changed()

    def set_find_results(self, results):
        r = self.renderer
        was_dim = r.dim_others and bool(r.find_hexes)
        r.find_hexes = set(results)
        r.dim_others = self.dim_var.get()
        r.find_outline = self.highlight_var.get()
        if was_dim or (r.dim_others and r.find_hexes):
            r.refresh_all_fills()
        r.draw_find()
        self.column.find_bar.show_results(results)

    def on_hover(self, h):
        self.update_status_left()
        self.update_hover_card()

    def update_hover_card(self):
        h = self.map_view.hovered
        views = (self.map_view.hover_card, self.hover_panel)   # floating and docked (8.03)
        content = (dict(title="Hover over a hex", muted_title=True) if h is None
                   else self.hover_content(h))
        for view in views:
            view.set_content(**content)

    def _on_hover_routes(self):
        """View > Routes in the Hover Window (11.07): the kinds its Routes fold lists,
        and the Showcase card's, remembered in the settings."""
        for kind, var in self.hover_route_vars.items():
            self.settings.set(f"hover_{kind}", bool(var.get()))
        self.update_hover_card()
        if self.mode == SHOWCASE:
            self.column.refresh()

    def toggle_hover_fold(self, key):
        """Fold or unfold one of the hover window's folds (10.10): the same in the
        floating and the docked window, kept in the settings."""
        folded = set(self.hover_folds)
        folded ^= {key}
        self.hover_folds = [k for k, _name in HOVER_SECTIONS if k in folded]
        self.settings.set("hover_folds", self.hover_folds)
        for view in (self.map_view.hover_card, self.hover_panel):
            view.set_folded(self.hover_folds)

    def link_text(self, end):
        """How a link's far end is named: "Caves (3, 4)", with the hex's name if it has one."""
        (lid, scale), (q, r) = end
        lv = self.doc.level(lid)
        cell = self.doc.layers.get(end[0], {}).get((q, r))
        name = f": {cell.name}" if cell is not None and cell.name else ""
        where = lv.name if lv else "missing Level"
        if scale and self.doc.has_scale(scale):
            where += f", {self.doc.scale_name(scale)}"
        return f"{where} ({q}, {r}){name}"

    def link_line(self, link):
        """A portal as the hover window, Hex details and the Showcase card list it:
        "Portal: Caves (3, 4)", "Portal (one-way): ..." or, for one that only comes in,
        "Portal from ..." (10.02)."""
        far = self.link_text(link.end)
        if link.way == LINK_IN:
            return f"Portal from {far}"
        return f"Portal (one-way): {far}" if link.way == LINK_OUT else f"Portal: {far}"

    def choose_default_marker(self, parent=None):
        """The marker new links get (7.18): kept in the settings, so it applies to every
        map on this computer."""
        d = self.doc.link_marker
        got = MarkerDialog(parent or self.root, self, "Default portal marker", d.get("shape"),
                           d.get("color") or MARKER_DEFAULT["color"], random=d.get("random", True),
                           note="New portals get this marker. Change one portal's marker with "
                                "Marker... under Portals in Hex details.").show()
        if got is not None:
            self.doc.link_marker = dict(got)
            self.settings.set("link_marker", dict(got))
            self.settings.save()
            self.link_bar.refresh()   # the Link tool's options show it (9.15)
            self.annotate_bar.link_bar.refresh()

    def on_link_way(self):
        """The Link tool's Two-way / One-way switch: kept for next time."""
        self.settings.set("link_one_way", bool(self.link_one_way_var.get()))
        self.settings.save()
        self.map_view.link.draw()   # the line's arrow shows one way

    def follow_link(self, end):
        """Jump along a link: show the far end's Level and select the hex there."""
        layer, h = end
        lv = self.doc.level(layer[0])
        if lv is None or not self.doc.has_scale(layer[1]):
            self.flash_status("That portal leads to a Level or Scale that no longer exists.")
            return
        self.map_view.cancel_gesture()
        self._land(h, lambda: self.doc.show_sheet(self.doc.sheet_key_for(layer, h)))
        self.flash_status(f"Went through the portal to {self.link_text(end)}.")

    def describe_hex(self, h, brief=True, with_tags=True, with_links=True):
        """(title, named, lines, coords) for a hex. The brief form is cut short as the
        hover window is, and includes the notes and attachment. The full form is the
        Showcase card's, which shows those two on their own."""
        p = self.hex_parts(h, brief)
        lines = (p["tags"] if with_tags else []) + p["fields"] + (p["notes"] if brief else [])
        lines += p["paint"] + p["shared"] + p["icons"]
        if with_links:
            lines += [self.link_line(link) for link in self.doc.links(h)]
        title, named = self.doc.hex_title(h)
        return title, named, lines, p["coords"]

    def hex_parts(self, h, brief=True):
        """The parts of a hex's description, as lists of lines (10.10): "tags" (its tag
        lines), "fields" (the standard fields, then the others), "notes" (its notes and
        attachment), "paint" (a photo's, Air's or Void's line), "shared" (a hex two or
        three big hexes share), "icons" ("Icons: ..."), and "coords" (a line). The brief
        form, the hover window's, cuts long lists short ("+N more")."""
        doc = self.doc
        cell = doc.cells.get(h)
        out = {"tags": [], "fields": [], "notes": [], "paint": [], "shared": [], "icons": []}
        # Rule tags are marked, with the rule's name: the hover window never takes the
        # pointer, so its badge can't show the name on hover. Tags a small hex takes from
        # its big hex say so: [from World]; tags from the paint's swatch name it: [color:
        # deep water (Terrain & Biomes)], from an icon, the icon: [icon: Star (Shapes)],
        # and from a route, the route: [route: Ashrun (River)].
        paths = [path + (f"  [from {rule}]" if state == "from" else
                         f"  [{STATE_WORDS.get(state, state)}: {rule}]" if state else "")
                 for path, state, rule in self.tag_rows(h)]
        out["tags"] = paths[:4] if brief else paths
        if brief and len(paths) > 4:
            out["tags"].append(f"+{len(paths) - 4} more tags")
        # The standard fields (9.10) first, each on its line: "Elevation: 1 (set here)".
        fields = out["fields"]
        fields += [f"{f.name}: {format_field_value(f, v)}" + (" (set here)" if own else "")
                   for f, v, own in doc.standard_fields(h) if v is not None]
        if cell is not None or h in doc.auto or doc.has_above() or doc.paths_at(h):
            values = [(f, cell.fields.get(f.id) if cell else None) for f, _ in doc.hex_fields(h)]
            shown = [f"{f.name}: {format_field_value(f, v)}" for f, v in values if v is not None]
            fields += shown[:5] if brief else shown
            if brief and len(shown) > 5:
                fields.append(f"+{len(shown) - 5} more fields")
        if cell is not None:
            if cell.notes:
                note = " ".join(cell.notes.split())
                out["notes"].append(note if len(note) <= 150 or not brief
                                    else note[:147].rstrip() + "...")
            if cell.attachment:
                out["notes"].append("Attachment: " + (
                    cell.attachment if is_url(cell.attachment)
                    else os.path.basename(cell.attachment)))
        fill, src = doc.fill_info(h)
        if isinstance(fill, PhotoFill):
            where = doc.source_label(src, h)
            out["paint"].append(f"Photo, {'tiled' if fill.mode == 'tile' else 'cropped'} "
                                f"({where})")
        elif is_special(fill):
            out["paint"].append(f"{SPECIAL_NAMES[fill]} ({doc.source_label(src, h)})")
        shared = doc.shared_note(h)   # a hex two or three big hexes share (7.21)
        if shared:
            out["shared"].append(shared)
        icon_names = [i.label() for i in reversed(cell.icons)] if cell is not None else []
        tag_icon = doc.tag_icon_info(h)
        if tag_icon[0] is not None:
            icon_names.append(f"{tag_icon[0].label()} (from {doc.tags[tag_icon[1]].name})")
        icon_names += [f"{i.label()} (from color)" for i in reversed(doc.color_icons(h))]
        pattern = doc.tag_pattern_info(h)   # under them all (11.15)
        if pattern[0] is not None:
            icon_names.append(f"{pattern[0].label()} (from {doc.tags[pattern[1]].name})")
        if icon_names:
            if brief and len(icon_names) > 4:
                shown = ", ".join(icon_names[:4]) + f", +{len(icon_names) - 4} more"
            else:
                shown = ", ".join(icon_names)
            out["icons"].append(f"Icons: {shown}")
        q, r = h
        col, row = axial_to_offset(q, r, doc.pointy)
        out["coords"] = f"axial {q},{r}   offset {col},{row}"
        return out

    def hover_content(self, h):
        """What the hover window shows for hex h (10.10, 11.06), as `set_content`'s
        keywords: the name; its notes and attachment; then the folds: Coordinates (with
        the shared-hex note), Routes, Portals, Tags & Fields (the tag lines, Elevation
        and Obstructed View?, the other fields, then the paint line for a photo, Air or
        Void) and Icons (their names, without "Icons:")."""
        doc = self.doc
        p = self.hex_parts(h)
        title, named = doc.hex_title(h)
        icons = p["icons"][0][len("Icons: "):] if p["icons"] else ""
        return dict(title=title, muted_title=not named, body="\n".join(p["notes"]),
                    routes=self.route_lines(h, brief=True), portals=self.portal_lines(h),
                    sections={"coords": "\n".join([p["coords"]] + p["shared"]),
                              "tags": "\n".join(p["tags"] + p["fields"] + p["paint"]),
                              "icons": icons})

    def route_lines(self, h, brief=False):
        """The routes on hex h, on the working Level, as the hover window's Routes fold and
        the Showcase card list them (11.06): crossing, then bordering, then endpoints, the
        kinds switched on in View > Routes in the Hover Window (11.07), each
        [(look, name)]: the style's look (color, width, line, border, border color) for
        its sample, and the route's name, or its style's when it has none. The brief
        form, the hover window's, cuts more than 6 short with a "+N more routes" line
        (look None)."""
        out = []
        for (kind, _label), routes in zip(ROUTE_KINDS, self.doc.hex_routes(h)):
            if not self.hover_route_vars[kind].get():   # switched off (11.07)
                continue
            for path in routes:
                st = self.doc.path_style(path.style) or MISSING_STYLE
                look = (st.color, st.width, st.line, st.border, st.border_color)
                out.append((look, path.name or st.name))
        if brief and len(out) > 6:
            out[5:] = [(None, f"+{len(out) - 5} more routes")]
        return out

    def portal_lines(self, h):
        """The portals of hex h as the hover window's Portals fold and the Showcase card
        list them (11.06): [(text, color, far end)], each in its marker's color (a portal
        from before 7.18, with no marker, in the old ring's yellow); the far end is None
        for one that only comes in (S7-71), which is plain text, not clickable."""
        return [(self.link_line(link), link.color or LINK_MARK,
                 link.end if link.can_go else None) for link in self.doc.links(h)]

    def tag_rows(self, h):
        """[(path, state, rule name)] for a hex's tags: state is "" for a tag assigned by
        hand, "auto" for one a rule adds, "kept" for one kept from a rule, "from" for
        one a small hex takes from its big hex (the name is then that Scale's), "color"
        for one from the swatch its paint came from (the name is the swatch's), "icon"
        for one from an icon on it (the name is the palette icon's, 8.10), and "path"
        for one from a path (the name is the path's, 9.12)."""
        doc = self.doc
        out = []
        for t in doc.all_tags(h):
            if t not in doc.tags:
                continue
            state = doc.tag_state(h, t)
            if state == "inherited":
                out.append((doc.path(t), "from", doc.scale_name(doc.sheet.scale - 1)))
                continue
            if state == "color":
                out.append((doc.path(t), "color", doc.swatch_label(doc.color_link(h))))
                continue
            if state == "icon":
                names = [doc.palette_icon_label(i.id) for i in doc.icon_tag_sources(h, t)]
                out.append((doc.path(t), "icon", ", ".join(dict.fromkeys(names))))
                continue
            if state == "path":
                names = [doc.path_label(p) for p in doc.path_tag_sources(h, t)]
                out.append((doc.path(t), "path", ", ".join(dict.fromkeys(names))))
                continue
            state = state if state in ("auto", "kept") else ""
            rule = ""
            if state:
                rules = doc.rules_adding(t)
                rule = rules[0].name if rules else "rule removed"
            out.append((doc.path(t), state, rule))
        return out

    def _on_hover_visible(self):
        # Hiding the hover window stashes it, so a button can bring it back (7.27).
        if self.hover_visible_var.get():
            if self.stash.is_stashed("hover"):
                self.stash.unstash("hover")
            else:
                self._set_hover(True)
        else:
            self.stash.stash("hover")

    # ------------------------------------------------------------ status bar and title
    def flash_status(self, text, ms=4500):
        self._flash = text
        if self._flash_job is not None:
            self.root.after_cancel(self._flash_job)
        self._flash_job = self.root.after(ms, self.clear_flash)
        self.update_status_left()
        if self.mode != PAINT:   # no status bar there
            self.toast.show(text)

    def clear_flash(self):
        if self._flash_job is not None:
            self.root.after_cancel(self._flash_job)
        self._flash = None
        self._flash_job = None
        self.toast.hide()
        self.update_status_left()

    def update_status(self):
        self.update_status_left()
        doc = self.doc
        g = doc.grid
        orient = "pointy top" if doc.pointy else "flat top"
        painted = sum(1 for h, c in doc.cells.items() if c.paint and h in doc.view_set)
        tagged = sum(1 for h, c in doc.cells.items() if c.tags and h in doc.view_set)
        sel = len(self.selection.hexes)
        parts = [f"{g.shape}, {orient}", f"{len(doc.view_order)} cells", f"{painted} painted",
                 f"{tagged} tagged"]
        if sel:
            parts.append(f"{sel} selected")
        parts.append(f"hex size {self.map_view.size:.0f} px")
        if self.doc.sheet.scale != self.doc.top_scale:
            parts.insert(0, f"Scale: {self.doc.scale_name()}")
        if self.level_name():
            parts.insert(0, f"Level: {self.level_name()}")
        self.status_right_var.set("    ".join(parts))

    def update_status_left(self):
        if self._flash:
            self.status_var.set(self._flash)
            return
        h = self.map_view.hovered
        if h is None:
            self.status_var.set(self.tool_hint(self.map_view.tool()))
            return
        q, r = h
        col, row = axial_to_offset(q, r, self.doc.pointy)
        text = f"Hover   axial ({q}, {r})    cube ({q}, {r}, {-q - r})    offset ({col}, {row})"
        anchor = self.selection.anchor
        if anchor is not None and anchor in self.doc.view_set:
            text += f"    distance from selected: {hex_distance(h, anchor)}"
        fill = self.doc.effective_fill(h)
        if is_special(fill):   # they look like an empty hex or the background: name them
            text += f"    {SPECIAL_NAMES[fill]}"
        shared = self.doc.shared_note(h)
        if shared:
            text += f"    {shared}"
        self.status_var.set(text)

    def tool_hint(self, tool):
        """The status bar's hint for a tool, with the Level keys as they are now."""
        hint = TOOL_HINTS.get(tool, "")
        if tool == "link":
            keys = " / ".join(k for k in (self.shortcut_text("level.down"),
                                          self.shortcut_text("level.up")) if k)
            hint += (f" {keys} between the clicks: a portal across Levels." if keys else
                     " Change Level between the clicks for a portal across Levels.")
        return hint

    def update_title(self):
        where = ", ".join(x for x in (self.level_name(),
                                      self.doc.sheet.scale != self.doc.top_scale and
                                      self.doc.scale_name()) if x)
        where = f" ({where})" if where else ""
        title = f"{'*' if self.doc.dirty else ''}{self.display_name}{where} - {APP_TITLE}"
        if title != self._title:
            self._title = title
            self.root.title(title)

    def _update_undo_ui(self):
        """Name the next undo and redo steps, and enable them when the mode allows them."""
        doc = self.doc
        for index, step, buttons in ((0, doc.next_undo(), (self.undo_btn,
                                                            self.annotate_bar.undo_button)),
                                     (1, doc.next_redo(), (self.redo_btn,
                                                            self.annotate_bar.redo_button))):
            word = "Undo" if index == 0 else "Redo"
            ok = step is not None and doc.allows(step.kind)
            self.edit_menu.entryconfigure(index, label=f"{word} {step.label}" if step else word,
                                          state="normal" if ok else "disabled")
            for b in buttons:
                b.state(["!disabled"] if ok else ["disabled"])

    # ------------------------------------------------------------ tools, colors, the current tag
    def _on_tool_change(self):
        if self.tool_var.get() != "link":
            self.map_view.link.cancel()
        self._sync_tool_options()
        self.show_erase_mode(0)
        self.map_view.restore_cursor()
        self.map_view.set_hover(self.map_view.hovered, force=True)
        self.map_view.light_route()   # the Route Tool's lit route comes or goes (10.08)
        self.update_status_left()
        self.annotate_bar.sync()

    def set_fill(self, fill, link=None):
        """Choose what the Paintbrush applies: a color or a photo, from the swatch `link`
        (palette id, swatch id) or, with None, a custom color."""
        self.current_fill = fill.lower() if isinstance(fill, str) else fill
        self.current_link = tuple(link) if link else None
        self._refresh_swatches()
        if self.tool_var.get() != "paint":
            self.tool_var.set("paint")
        self._on_tool_change()

    def current_color(self):
        """The color the Paintbrush applies, or the color standing for Air or Void."""
        f = self.current_fill
        return special_color(f) if is_special(f) else fill_color(f)

    def step_swatch(self, delta):
        """Shift+wheel with the Paintbrush (7.10): the next (+1) or previous (-1) swatch
        in the strip (Air, Void, then the current palette's), wrapping round at the
        ends. From a custom color it starts at a swatch of the same color, or else at
        the first (or last)."""
        pal = self.doc.palette(self.doc.active_palette)
        # As the strip shows them: Air and Void first (they link to no swatch).
        items = [(None, sw) for sw in SPECIAL_SWATCHES] + \
            [(pal.id, sw) for sw in (pal.swatches if pal else ())]
        n = len(items)
        link = self.current_link
        keys = [(pid, sw.id) for pid, sw in items]
        if link and tuple(link) in keys:
            i = (keys.index(tuple(link)) + delta) % n
        else:
            same = [k for k, (_p, sw) in enumerate(items) if sw.fill == self.current_fill]
            # From a custom color, start at the palette's first color, not at Air.
            first = len(SPECIAL_SWATCHES) % n
            i = (same[0] + delta) % n if same else (first if delta > 0 else n - 1)
        pid, sw = items[i]
        self.set_fill(sw.fill, (pid, sw.id) if pid else None)
        for strip in (self.strip, self.annotate_bar.strip):
            strip.show_index(i)
        self.flash_status(swatch_text(self.doc, sw), ms=2500)

    def step_icon(self, delta):
        """Shift+wheel with the Icon Stamp (9.04): the next (+1) or previous (-1) icon of
        the icon palette on show, wrapping round, picked for stamping and named."""
        icons = self.icon_strip.items()
        if not icons:
            return
        ids, n = [icon.id for icon in icons], len(icons)
        i = ((ids.index(self.stamp_icon) + delta) % n if self.stamp_icon in ids
             else 0 if delta > 0 else n - 1)
        self.set_stamp_icon(ids[i])
        for strip in (self.icon_strip, self.annotate_bar.icon_strip):
            strip.show_index(i)
        self.flash_status(icon_text(self.doc, icons[i]), ms=2500)

    def set_path_style(self, sid, pick_tool=True):
        """Pick the Route Tool's style (9.13): the next route is drawn in it, Between or
        Through as the style says (the switch can change it), and the tool is picked. A
        style of another route palette brings its palette on show (10.07)."""
        st = self.doc.path_style(sid)
        if st is None:
            return
        self.path_style = sid
        self.settings.set("path_style", sid)
        self.path_kind_var.set(st.placement)
        pal = self.doc.route_palette_of(sid)
        if pal is not None and pal.id != self.route_palette:
            self.use_route_palette(pal.id, pick=False)
        self.refresh_path_strips()
        if pick_tool and self.tool_var.get() != "path":
            self.tool_var.set("path")
            self._on_tool_change()

    def route_styles(self):
        """The styles of the route palette on show: the strip's."""
        pal = self.doc.route_palette(self.route_palette)
        return pal.styles if pal is not None else []

    def use_route_palette(self, pid, pick=True):
        """Show a route palette in the Route Tool's strip (10.07), remembered in the
        settings; not an undo step. With `pick`, its style of the same name as the one
        picked (a muted twin's River for River) is picked, else its first; the tool isn't."""
        pal = self.doc.route_palette(pid)
        if pal is None:
            return
        self.route_palette = pid
        self.settings.set("route_palette", pid)
        if pick and pal.styles and self.path_style not in {st.id for st in pal.styles}:
            old = self.doc.path_style(self.path_style)
            same = next((st for st in pal.styles if old is not None and st.name == old.name),
                        pal.styles[0])
            self.set_path_style(same.id, pick_tool=False)
        self.refresh_path_strips()
        if self.route_palettes_window is not None:
            self.route_palettes_window.refresh()

    def show_path_style(self, sid):
        """Scroll the strips so a style of the palette on show is in view."""
        ids = [st.id for st in self.route_styles()]
        if sid in ids:
            for bar in (self.path_bar, self.annotate_bar.path_bar):
                bar.strip.show_index(ids.index(sid))

    def step_path_style(self, delta):
        """Shift+wheel with the Route Tool: the next (+1) or previous (-1) style of the
        palette on show, wrapping round, picked and named."""
        styles = self.route_styles()
        if not styles:
            return
        ids, n = [st.id for st in styles], len(styles)
        i = ((ids.index(self.path_style) + delta) % n if self.path_style in ids
             else 0 if delta > 0 else n - 1)
        self.set_path_style(ids[i])
        self.show_path_style(ids[i])
        self.flash_status(style_text(self.doc, styles[i]), ms=2500)

    def new_path_style(self):
        """The + at the end of the style strip (9.14, 10.07)."""
        return new_style(self)

    def path_style_menu(self, strip, e):
        """Right-click a style in the strip: Edit style..., Rename..., Delete."""
        return style_menu(self, strip, e)

    def open_route_palettes(self):
        """Edit > Route Palettes... (10.07; Paint only, as palettes are)."""
        if not self._permits(EDIT_PATH_STYLES):
            self.explain_blocked(EDIT_PATH_STYLES)
            return
        if self.route_palettes_window is None:
            self.route_palettes_window = RoutePalettesWindow(self)
        else:
            self.route_palettes_window.lift()

    def save_route_palettes(self):
        try:
            self.route_palette_file.save(self.doc.global_route_palettes_for_save())
        except OSError as exc:
            self.flash_status(f"Could not save your route palettes: {exc}")

    def refresh_path_strips(self):
        """The Route Tool's rows: the route palette dropdowns and strips. A picked style
        or a palette on show that is gone (deleted, undone, or another map's) gives way:
        the style to River, the palette to the picked style's (10.07)."""
        doc = self.doc
        if doc.path_style(self.path_style) is None:
            self.path_style = DEFAULT_STYLE
        if doc.route_palette(self.route_palette) is None:
            self.route_palette = doc.route_palette_of(self.path_style).id
        for bar in (self.path_bar, self.annotate_bar.path_bar):
            bar.refresh()

    def rename_path(self, pid):
        p = self.doc.paths.get(pid)
        if p is None:
            return
        name = StringDialog(self.root, self.px, "Rename route", "Route name (empty: none):",
                            p.name).show()
        if name is not None:
            self.doc.rename_path(pid, name)

    def choose_color(self):
        result = colorchooser.askcolor(color=self.current_color(), parent=self.root,
                                       title="Choose a paint color")
        if result and result[1]:
            self.set_fill(str(result[1]))

    def _refresh_swatches(self):
        """Redraw the swatch strips and the current-fill swatches (the toolbar's and
        Annotate's floating one)."""
        self._current_thumbs = []   # Tk forgets images nobody holds
        for strip, cv in ((self.strip, self.current_swatch),
                          (self.annotate_bar.strip, self.annotate_bar.current_swatch)):
            strip.redraw()
            cv.delete("all")
            size = int(cv.cget("width"))
            c = size / 2.0
            if is_special(self.current_fill):
                draw_special(cv, self.current_fill, c, c, scale_of(self.px))
                continue
            if isinstance(self.current_fill, PhotoFill):
                thumb = self.photos.thumb(self.current_fill, size)
                if thumb is not None:
                    self._current_thumbs.append(thumb)
                    cv.create_image(c, c, image=thumb)
                    continue
            cv.create_image(c, c, image=hex_image(self.current_color(), size, 0.42,   # 9.18
                                                  bg=cv.cget("bg"), master=cv))

    # ------------------------------------------------------------ palettes and photos
    def refresh_palette_ui(self):
        doc = self.doc
        palettes = doc.all_palettes()
        self._palette_ids = [p.id for p in palettes]
        self.palette_cb.configure(values=[p.name for p in palettes] + ["Edit palettes..."])
        active = doc.palette(doc.active_palette)
        self.palette_var.set(active.name)
        self.strip.set_palette(active)
        self.annotate_bar.strip.set_palette(active)
        self.annotate_bar.refresh_palettes(palettes, active.id)
        self._refresh_swatches()
        if self.palette_manager is not None:
            self.palette_manager.refresh()

    def _on_palette_pick(self, e):
        self.palette_cb.selection_clear()
        i = self.palette_cb.current()
        self.map_view.canvas.focus_set()
        if 0 <= i < len(self._palette_ids):
            self.use_palette(self._palette_ids[i])
        else:
            self.palette_var.set(self.doc.palette(self.doc.active_palette).name)
            self.open_palette_manager()

    def use_palette(self, pid):
        self.doc.use_palette(pid)

    def new_swatch(self):
        """The + hexagon at the end of the swatch strip (8.08): make a swatch for the
        palette on show in the swatch editor; OK adds it at the end of the strip and picks
        it. A built-in palette can't change, so it first offers an editable copy."""
        if not self._permits(EDIT_PALETTES):   # palettes are Paint's (S4-17)
            self.explain_blocked(EDIT_PALETTES)
            return
        pal = self.doc.palette(self.doc.active_palette)
        if pal.builtin:
            name = f"{pal.name} (copy)"
            if not messagebox.askyesno(
                    "New swatch", f"“{pal.name}” is built in, so it can't change.\n\n"
                    f"Make an editable copy, “{name}”, and add the new swatch there?",
                    parent=self.root):
                return
            pid = self.doc.duplicate_palette(pal.id, name=name)
            self.use_palette(pid)
            pal = self.doc.palette(pid)
        # It starts as the color being painted with (a neutral grey for Air or Void).
        fill = self.current_fill
        start = fill.copy() if isinstance(fill, PhotoFill) else \
            ("#9e9e9e" if is_special(fill) else fill)
        session = DraftSwatchSession(self, pal.id, start)
        IconEditor(self, session, modal=True).show()
        if session.added is not None:
            sw = self.doc.swatches_by_link()[(pal.id, session.added)]
            self.set_fill(sw.fill, (pal.id, sw.id))
            self.strip.show_index(len(self.strip.items()) - 1)

    def open_palette_manager(self):
        if not self._permits(EDIT_PALETTES):
            self.explain_blocked(EDIT_PALETTES)
            return
        if self.palette_manager is None:
            self.palette_manager = PaletteManager(self)
        else:
            self.palette_manager.lift()

    def save_palette_library(self):
        try:
            self.palette_library.save(self.doc.global_palettes_for_save())
        except OSError as exc:
            self.flash_status(f"Could not save your palettes: {exc}")

    def import_photo_file(self, parent):
        """Ask for an image file and add it to the photo folder (needs Pillow).
        Returns (PhotoFill, path) or (None, None)."""
        path = filedialog.askopenfilename(parent=parent, title="Choose a photo",
                                          filetypes=PHOTO_TYPES)
        if not path:
            return None, None
        try:
            name, data, avg = import_photo(path)
            self.photo_store.write(name, data)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Photo", f"Could not use this image:\n{exc}", parent=parent)
            return None, None
        return PhotoFill(name, "crop", avg=avg), path

    def show_move_text(self, name, text):
        """The Move tool's options rows: the drop's mode and what it will do (8.14)."""
        for bar in (self.move_bar, self.annotate_bar.move_bar):
            bar.show(name, text)

    def show_erase_mode(self, state):
        """Erase's legends follow the modifier keys held (event `state`), 8.12."""
        for legend in (self.erase_legend, self.annotate_bar.erase_legend):
            legend.show(state)

    def _on_keep_inherited(self):
        """Erase's "Make inherited icons permanent?" changed (11.16): remembered."""
        self.settings.set("keep_inherited_icons", bool(self.keep_inherited_var.get()))

    # ------------------------------------------------------------ icons
    def set_stamp_icon(self, iid):
        """Choose the palette icon the Icon Stamp stamps, and pick the Icon Stamp."""
        self.stamp_icon = iid
        self._refresh_icon_marks()
        if self.tool_var.get() != "stamp":
            self.tool_var.set("stamp")
        self._on_tool_change()

    def _refresh_icon_marks(self):
        """Redraw what shows the stamp's icon: the strips, the toolbar's current icon and
        the Icons section's line."""
        self.icon_panel.mark_selected()
        for strip in (self.icon_strip, self.annotate_bar.icon_strip):
            strip.redraw()
        cv = self.current_icon
        cv.delete("all")
        icon = self.doc.palette_icon(self.stamp_icon)
        if icon is not None:
            size = int(cv.cget("width"))
            draw_icon_thumb(cv, icon, size / 2, size / 2, size * 0.48,
                            self.fonts.ui.actual("family"))

    def _sync_tool_options(self):
        """Show the current tool's own options in the toolbar's row (9.03): Select's
        hint, the color palette for the Paintbrush, the icon palette for the Icon Stamp,
        Move's line, Erase's legend, the Path and Link tools' rows."""
        row = self.option_rows.get(self.TOOL_ROWS.get(self.tool_var.get()))
        if row is not self._shown_options:
            if self._shown_options is not None:
                self._shown_options.pack_forget()
            if row is not None:
                row.pack(side="left", fill="x", expand=True)
            self._shown_options = row

    def refresh_icon_palette_ui(self):
        doc = self.doc
        palettes = doc.all_icon_palettes()
        self._icon_palette_ids = [p.id for p in palettes]
        self.icon_palette_cb.configure(values=[p.name for p in palettes]
                                       + ["Edit icon palettes..."])
        active = doc.icon_palette(doc.active_icon_palette)
        self.icon_palette_var.set(active.name)
        self.icon_strip.set_palette(active)
        self.annotate_bar.icon_strip.set_palette(active)
        self.annotate_bar.refresh_icon_palettes(palettes, active.id)
        self._refresh_icon_marks()
        if self.icon_palette_manager is not None:
            self.icon_palette_manager.refresh()
        ed = self.icon_editor
        if ed is not None and isinstance(ed.session, PaletteIconSession):
            # A palette icon open from the strip: Undo or Remove can take it away.
            if ed.session.exists():
                ed.refresh()
            else:
                ed.close()

    def _on_icon_palette_pick(self, e):
        self.icon_palette_cb.selection_clear()
        i = self.icon_palette_cb.current()
        self.map_view.canvas.focus_set()
        if 0 <= i < len(self._icon_palette_ids):
            self.use_icon_palette(self._icon_palette_ids[i])
        else:
            self.icon_palette_var.set(self.doc.icon_palette(self.doc.active_icon_palette).name)
            self.open_icon_palette_manager()

    def use_icon_palette(self, pid):
        self.doc.use_icon_palette(pid)

    def new_palette_icon(self, pid=None, parent=None):
        """The + hexagon at the end of the icon strip (8.09), or New icon... in the icon
        palette manager: make an icon for the palette in the icon editor; OK adds it at the
        end and picks it for stamping. A built-in palette can't change, so it first offers
        an editable copy."""
        if not self._permits(EDIT_ICON_PALETTES):   # icon palettes are Paint's, like palettes
            self.explain_blocked(EDIT_ICON_PALETTES)
            return
        pal = self.doc.icon_palette(pid or self.doc.active_icon_palette)
        if pal.builtin:
            name = f"{pal.name} (copy)"
            if not messagebox.askyesno(
                    "New icon", f"“{pal.name}” is built in, so it can't change.\n\n"
                    f"Make an editable copy, “{name}”, and add the new icon there?",
                    parent=parent or self.root):
                return
            new = self.doc.duplicate_icon_palette(pal.id, name=name)
            self.use_icon_palette(new)
            pal = self.doc.icon_palette(new)
        # It starts as the icon being stamped, under a new name.
        start = self.doc.palette_icon(self.stamp_icon)
        draft = (start.copy() if start is not None else Icon()).placed_copy()
        draft.link, draft.name = None, ""
        session = DraftPaletteIconSession(self, pal.id, draft)
        IconEditor(self, session, modal=True).show()
        if session.added is not None:
            self.set_stamp_icon(session.added)
            for strip in (self.icon_strip, self.annotate_bar.icon_strip):
                strip.show_index(len(strip.items()) - 1)

    def edit_palette_icon(self, pid, iid, on_close=None):
        """Open an icon palette's icon in the icon editor (read-only when built in)."""
        if self.icon_editor is not None and on_close is None:
            self.icon_editor.close()
        editor = IconEditor(self, PaletteIconSession(self, pid, iid), on_close=on_close)
        if on_close is None:
            self.icon_editor = editor
        return editor

    def link_icon_to_tags(self, iid):
        """The Icons section's "Link icon to tag" (8.10): tick the tags a palette icon
        carries. A built-in icon can't change, so its palette is copied first ("Shapes
        (copy)", reused if you have one) and the copy's icon gets the tags; the Icon Stamp
        moves to it if it held the built-in one."""
        if not self._permits(EDIT_ICON_PALETTES):
            self.explain_blocked(EDIT_ICON_PALETTES)
            return
        doc = self.doc
        tags = IconTagsDialog(self.root, self, iid).show()
        if tags is None:
            return
        pal, icon = doc.palette_of_icon(iid), doc.palette_icon(iid)
        if pal.builtin:
            if not tags:
                return   # nothing to give it
            name = f"{pal.name} (copy)"
            copy = next((p for p in doc.icon_palettes if p.name == name), None)
            same = next((i for i in copy.icons if i.look_key() == icon.look_key()), None) \
                if copy is not None else None
            if same is None:
                pid = doc.duplicate_icon_palette(pal.id, name=name)
                copy = doc.icon_palette(pid)
                same = copy.icons[pal.icons.index(icon)]
            if self.stamp_icon == iid:   # without picking the Icon Stamp
                self.use_icon_palette(copy.id)
                self.stamp_icon = same.id
                self._refresh_icon_marks()
            pal, iid = copy, same.id
        set_icon_tags(self.root, self, pal.id, iid, tags)

    def open_icon_palette_manager(self):
        if not self._permits(EDIT_ICON_PALETTES):
            self.explain_blocked(EDIT_ICON_PALETTES)
            return
        if self.icon_palette_manager is None:
            self.icon_palette_manager = IconPaletteManager(self)
        else:
            self.icon_palette_manager.lift()

    def _canvas_under(self, x_root, y_root):
        try:
            w = self.root.winfo_containing(x_root, y_root)
        except (KeyError, tk.TclError):
            return False
        return w is self.map_view.canvas

    def drag_icon_over(self, x_root, y_root):
        """While an icon from the strip is dragged, outline the hex it would land on."""
        mv = self.map_view
        if self._canvas_under(x_root, y_root):
            c = mv.canvas
            mv.set_hover(mv.view.hex_at(x_root - c.winfo_rootx(), y_root - c.winfo_rooty()))
        else:
            mv.set_hover(None)

    def drop_icon(self, iid, x_root, y_root):
        """An icon dragged from the icon strip and let go over the map: place it there."""
        icon = self.doc.palette_icon(iid)
        if icon is None or not self._canvas_under(x_root, y_root):
            return
        if not self._permits(EDIT_ICONS):
            self.explain_blocked(EDIT_ICONS)
            return
        c = self.map_view.canvas
        h = self.map_view.drop_icon_at(icon, x_root - c.winfo_rootx(), y_root - c.winfo_rooty())
        if h is not None:
            spot = ", at its saved spot" if icon.keeps_position else ""
            self.flash_status(f"Placed {icon.name or icon.label()} on hex ({h[0]}, {h[1]})"
                              f"{spot}.")

    def open_icon_editor(self, h):
        if self.icon_editor is not None:
            self.icon_editor.close()
        self.icon_editor = IconEditor(self, HexSession(self, h))

    def edit_icon_value(self, icon, base, title):
        """Edit a single icon in a modal editor (a tag's icon) and return the result."""
        session = ValueSession(icon, base, self.doc.pointy, title)
        IconEditor(self, session, modal=True).show()
        return session.icon

    # ------------------------------------------------------------ view options
    def fit_view(self):
        self.map_view.fit_view()

    def on_zoom_changed(self):
        size = self.map_view.size
        self.size_var.set(math.log(size))
        self.size_label.configure(text=f"{size:.0f} px")
        self.later("status", 50, self.update_status)

    def _on_size_slider(self, value):
        try:
            self.map_view.size_from_slider(float(value))
        except ValueError:
            pass

    def _on_labels(self):
        # Labels are Paint's view option; the other modes always hide them.
        self.renderer.show_labels = self.labels_var.get() and self.mode == PAINT
        self.map_view.redraw()

    def gaps_for(self, mode):
        """Whether `mode` shows hex borders (9.16): its own setting, Paint's on and the
        others' off to start."""
        stored = self.settings.get("gaps")
        if isinstance(stored, dict) and isinstance(stored.get(mode), bool):
            return stored[mode]
        return mode == PAINT

    def _on_gaps(self):
        """View > Hex Borders, the View section's box or V: the mode on screen's own
        setting (9.16). Image layers and photo fills follow it."""
        on = bool(self.gaps_var.get())
        stored = self.settings.get("gaps")
        stored = dict(stored) if isinstance(stored, dict) else {}
        stored[self.mode] = on
        self.settings.set("gaps", stored)
        self.settings.save()
        self.renderer.show_gaps = on
        self.map_view.redraw()

    def toggle_gaps(self):
        """V: hex borders on or off, in every mode. Showcase has no status bar or menu,
        so a short note says which, and fades."""
        self.gaps_var.set(not self.gaps_var.get())
        self._on_gaps()
        text = f"Hex borders {'on' if self.gaps_var.get() else 'off'}"
        if self.mode == SHOWCASE:
            self.toast.flash(text)
        else:
            self.flash_status(text, ms=1500)

    def _on_images_other_scales(self):
        """Show each image layer on every Scale, or only on the one it was added on
        (8.16). A way of looking at the map, so it works in every mode and Showcase and
        export show it as set."""
        on = self.images_other_var.get()
        self.settings.set("images_other_scales", on)
        self.doc.images_other_scales = on
        self.renderer.redraw_images()
        self.map_view.handles.draw()

    def _toggle_var(self, var, then):
        var.set(not var.get())
        then()

    def _on_other_levels(self):
        """Routes from other Levels and Portals from other Levels (11.05): the Layers
        section's boxes and the View menu's items share the variables. A way of looking
        at the map, so they work in every mode; Showcase draws as set, and the Export
        dialog starts as set. Remembered in the settings."""
        r = self.renderer
        r.other_routes = self.other_routes_var.get()
        r.other_portals = self.other_portals_var.get()
        self.settings.set("other_routes", r.other_routes)
        self.settings.set("other_portals", r.other_portals)
        r.draw_others()

    def _on_elevation_shading(self):
        """Elevation Shading (drop shadows, 11.12) is a way of looking at the map, so it
        works in every mode, and export saves it as shown. Remembered."""
        self.settings.set("elevation_shading", bool(self.elevation_var.get()))
        self.apply_shadow_settings()
        self.sync_shading_window()

    def open_shading_window(self):
        """View > Elevation Shading... (11.13): the drop shadows' settings."""
        win = self.shading_window
        if win is not None and win.winfo_exists():
            win.lift()
            return
        self.shading_window = ShadingWindow(self)

    def sync_shading_window(self):
        """The Elevation Shading window, if open, shows the settings, the map's
        orientation and the theme as they are now."""
        win = self.shading_window
        if win is not None and win.winfo_exists():
            win.refresh()

    def shadow_settings(self):
        """The shadows' settings (shadows.ShadowSettings) from the settings file."""
        s = self.settings
        unique = s.get("tree_shading") == "unique"
        return ShadowSettings(s.get("shadow_light"), s.get("shadow_width"),
                              s.get("tree_shadows"), s.get("tree_light") if unique else None,
                              s.get("tree_width") if unique else None)

    def apply_shadow_settings(self):
        """Draw the shadows as the settings now say (on or off, light, widths)."""
        r = self.renderer
        on, settings = bool(self.elevation_var.get()), self.shadow_settings()
        if (on, settings) == (r.elevation_shading, r.shadow_settings):
            return
        r.elevation_shading, r.shadow_settings = on, settings
        r.redraw_shadows()

    def _on_coord_mode(self, event=None):
        if event is not None:
            event.widget.selection_clear()
            self.map_view.canvas.focus_set()
        self.labels_var.set(True)
        self.renderer.coord_mode = self.coord_mode_var.get()
        self._on_labels()
        self.refresh_details()   # the Hex details readout uses the same style
        if self.find.active:
            self.find.run()

    def _sync_overlays(self):
        self.renderer.overlays = {"neighbors": self.neigh_var.get(), "line": self.line_var.get(),
                                  "range": self.range_var.get(), "radius": self.range_radius(),
                                  "movement": self.range_mode_var.get() == RANGE_MODES[1]}
        self.renderer.draw_selection()
        self.renderer.draw_hover()
        self.details.refresh()

    def _on_range_mode(self, event=None):
        if event is not None:
            event.widget.selection_clear()
        self.range_var.set(True)
        self._sync_overlays()
        self.map_view.canvas.focus_set()

    def _movement_changed(self):
        """Costs may have changed: redraw a movement range."""
        if self.renderer.overlays.get("movement") and self.renderer.overlays.get("range"):
            self.renderer.draw_selection()

    def _on_range_radius(self, event=None):
        self.range_radius()
        self.range_var.set(True)
        self._sync_overlays()

    def _on_panel_toggle(self):
        self._place_dividers()
        self.left_var.set(not self.left.collapsed)
        self.right_var.set(not self.right.collapsed)
        self.stash.refresh()   # folded, the left panel keeps the stash buttons in its strip

    def _show_panel(self, panel, show):
        if panel is self.right:
            self.popouts["details"].close()   # the menu means the panel at the right
        if panel is self.right and show:
            self.stash.unstash("details")
        panel.set_collapsed(not show)
        self._place_dividers()
        self.stash.refresh()

    def focus_find(self):
        if self.mode != PAINT:   # the side panels are hidden: use the Find bar over the map
            self.column.open_find()
            return
        self.stash.unstash("section:Find")
        sec = self.sections["Find"]
        if self.popouts["section:Find"].kind:   # popped out: it is already in view
            take_typing(self.find.entry)
            return
        if self.left.collapsed:
            self.left.set_collapsed(False)
            self.left_var.set(True)
            self.stash.refresh()
        if sec.collapsed:
            sec.toggle()
        take_typing(self.find.entry)
        self.root.update_idletasks()
        self.left.body.see(sec.frame)   # it may be anywhere in the panel (7.26)

    # ------------------------------------------------------------ grid
    def _sync_grid_controls(self):
        g = self.doc.grid
        self.shape_var.set(g.shape)
        self.orient_var.set("pointy" if g.pointy else "flat")
        self.width_var.set(g.columns)
        self.height_var.set(g.rows)
        self.radius_var.set(g.radius)
        self._update_shape_controls()

    def _update_shape_controls(self):
        shape = self.shape_var.get()
        rect_like = shape in ("Rectangle", "Parallelogram")
        free = shape == FREEFORM   # an explicit set of hexes: no sizes apply
        for sp, lbl in ((self.spin_w, self.cols_label), (self.spin_h, self.rows_label)):
            sp.state(["!disabled"] if rect_like else ["disabled"])
            lbl.configure(style="TLabel" if rect_like else "Muted.TLabel")
        self.spin_r.state(["disabled"] if rect_like or free else ["!disabled"])
        self.radius_label.configure(text="Side" if shape == "Triangle" else "Radius",
                                    style="Muted.TLabel" if rect_like or free else "TLabel")

    def _apply_grid(self, fit):
        shape = self.shape_var.get()
        old = self.doc.grid
        # Allow the current size even above the maximum (a map made with a higher one).
        top = max(self.expand_maximum(), old.columns, old.rows)
        w = self._int(self.width_var, 16, 1, top)
        h = self._int(self.height_var, 11, 1, top)
        r = self._int(self.radius_var, 6, 1 if shape == "Triangle" else 0, MAX_RADIUS)
        self._update_shape_controls()
        pointy = self.orient_var.get() == "pointy"
        if shape == FREEFORM:
            # Free-form from the dropdown keeps exactly the hexes the grid has now.
            cells = old.cells if old.shape == FREEFORM else frozenset(self.doc.grid_set)
            spec = GridSpec(FREEFORM, pointy, old.columns, old.rows, old.radius, cells=cells)
        else:
            # A rectangle that grew left or up keeps its origin when you resize it.
            origin = old.origin if shape == "Rectangle" and old.shape == "Rectangle" else (0, 0)
            spec = GridSpec(shape, pointy, w, h, r, origin=origin)
        if spec == old:
            return
        remap = self.doc.set_grid(spec)
        if remap is not None:
            self.selection.remap(remap)
            if self.details_window is not None:
                self.details_window.form.retarget([remap(x) for x in
                                                   self.details_window.form.fixed])
        self.selection.retain(self.doc.view_set)
        if self.icon_editor is not None:
            self.icon_editor.close()
        mv = self.map_view
        mv.view.pointy = self.doc.pointy
        self.sync_shading_window()
        mv.hovered = None
        self.renderer.hovered = None
        if fit:
            mv.fit_view()
        else:
            mv.center_view()
        self.refresh_details()
        self._rerun_find()
        self.update_status()

    def _on_shape_change(self, event=None):
        event.widget.selection_clear()
        self.map_view.canvas.focus_set()
        self._apply_grid(fit=True)

    def _on_orientation_change(self):
        self._apply_grid(fit=True)

    def _on_grid_param(self, event=None):
        self._apply_grid(fit=False)

    # ------------------------------------------------------------ editing
    def undo(self):
        self._history_step("undo")

    def redo(self):
        self._history_step("redo")

    def _history_step(self, command):
        """Undo or redo, unless the mode doesn't allow it. Undoing a step is an edit
        of the same kind, so Annotate can't take back a change to the tag library."""
        if not command_allowed(self.mode, command):
            self.explain_blocked(None)
            return
        if self.rules_window is not None and self.doc.rule_session_pending():
            self.rules_window.say_pending()
            return
        doc = self.doc
        doc.commit()
        step = doc.next_undo() if command == "undo" else doc.next_redo()
        if step is not None and not doc.allows(step.kind):
            verb = "Undoing" if command == "undo" else "Redoing"
            self.flash_status(f"{verb} '{step.label}' is only available in Paint mode (F1).")
            return
        if command == "undo":
            doc.undo()
        else:
            doc.redo()

    def clear_paint(self):
        """Clear Paint (the toolbar's button and the Edit menu) asks first (8.04), where
        the mode allows it at all."""
        if not self._permits(EDIT_CLEAR):
            self.explain_blocked(EDIT_CLEAR)
            return
        if self.confirm("clear_paint", "Clear Paint",
                        "Clear all paint on this Level and Scale? You can undo this.", "Clear"):
            self.doc.clear_paint()

    def confirm(self, qid, title, text, yes):
        """Ask before something big; True to go ahead. The question offers "Don't ask
        again", kept in the settings under `qid` once the user goes ahead with it ticked;
        Help > Show Warnings Again turns every such question back on."""
        skipped = self.settings.get("dont_ask")
        skipped = skipped if isinstance(skipped, list) else []
        if qid in skipped:
            return True
        answer = ConfirmDialog(self.root, self.px, title, text, yes).show()
        if not answer:
            return False
        if answer[1]:
            self.settings.set("dont_ask", skipped + [qid])
        return True

    def notice(self, qid, title, text, alt):
        """A warning you can carry on from (10.03): "alt" when `alt` (something to do
        about it) was chosen, else "ok". "Don't ask again" ticked keeps it away, whichever
        was chosen, until Help > Show Warnings Again."""
        skipped = self.settings.get("dont_ask")
        skipped = skipped if isinstance(skipped, list) else []
        if qid in skipped:
            return "ok"
        what, skip = NoticeDialog(self.root, self.px, title, text, alt).show() or ("ok", False)
        if skip:
            self.settings.set("dont_ask", skipped + [qid])
        return what

    def show_warnings_again(self):
        """Help > Show Warnings Again: every "Don't ask again" question asks again."""
        self.settings.set("dont_ask", [])
        self.flash_status("Questions you chose not to see will be asked again.")

    def open_details_window(self, hexes):
        if self.mode == SHOWCASE:   # read-only: the details card, not the editing window
            self.column.show_selection()
            return
        if self.details_window is None:
            self.details_window = DetailsWindow(self, hexes)
        else:
            self.details_window.retarget(hexes)

    def open_attachment(self, target):
        if not target:
            self.flash_status("There is no attachment to open.")
            return
        if is_url(target):
            webbrowser.open(target if "://" in target or target.startswith("mailto:")
                            else "https://" + target)
            return
        if not os.path.exists(target):
            messagebox.showwarning("File not found", f"The linked file can't be found:\n\n{target}"
                                   "\n\nIt may have been moved, renamed or deleted.",
                                   parent=self.root)
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(target)
            elif IS_MAC:
                subprocess.Popen(["open", target])
            else:
                subprocess.Popen(["xdg-open", target])
        except OSError as exc:
            messagebox.showerror("Could not open", str(exc), parent=self.root)

    # ------------------------------------------------------------ files
    def confirm_discard(self):
        """Offer Save / Don't Save / Cancel if there are unsaved changes. True = go ahead.
        An open Auto-tag rules window first asks whether to commit its changes."""
        if self.rules_window is not None and not self.rules_window.close():
            return False
        self.doc.commit()
        if not self.doc.dirty:
            return True
        answer = ask_save_changes(self.root, self.px, self.display_name)
        if answer == "save":
            return self.save()
        return answer == "discard"

    def new_map(self):
        if not self.confirm_discard():
            return
        self.current_path = None
        self.display_name = "Untitled"
        self.doc.new_map()

    def open_map(self):
        if not self.confirm_discard():
            return
        path = filedialog.askopenfilename(
            parent=self.root, title="Open map",
            filetypes=[("Hex maps", "*.hexmap *.json"), ("All files", "*.*")])
        if path:
            self.load_path(path)

    def load_path(self, path):
        try:
            data, notice = storage.read_map(path)
        except storage.MapFileError as exc:
            messagebox.showerror("Open failed", str(exc), parent=self.root)
            return False
        name = os.path.basename(path)
        if zipfile.is_zipfile(path):
            self.current_path, self.display_name = path, name
        else:
            # Older .json maps are imported; saving writes a new .hexmap file.
            self.current_path, self.display_name = None, f"{name} (imported)"
        self.doc.load(data)
        if notice:
            messagebox.showwarning("Newer map", notice, parent=self.root)
        return True

    def save(self):
        if self.current_path:
            return self._write(self.current_path)
        return self.save_as()

    def save_as(self):
        base = self.display_name.replace(" (imported)", "")
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Save map", defaultextension=".hexmap",
            initialfile=os.path.splitext(base)[0] + ".hexmap",
            filetypes=[("Hex map", "*.hexmap"), ("All files", "*.*")])
        if not path:
            return False
        if not path.lower().endswith(".hexmap"):
            path += ".hexmap"
        return self._write(path)

    def _write(self, path):
        self.doc.commit()
        try:
            missing = storage.write_map(path, self.doc, self.photo_store.read)
        except storage.MapFileError as exc:
            messagebox.showerror("Save failed", str(exc), parent=self.root)
            return False
        if missing:
            messagebox.showwarning("Missing photos", f"{len(missing)} photo(s) used in this map "
                                   "couldn't be found, so they weren't saved in it. Hexes using "
                                   "them show their average color.", parent=self.root)
        self.current_path = path
        self.display_name = os.path.basename(path)
        self.doc.mark_saved()
        self.flash_status(f"Saved {self.display_name}")
        return True

    def export_image(self):
        """Ctrl+E: the Export dialog (7.24), then where to save. The image is of what is
        on screen: the Level and Scale shown (below the base, the big hex dived into,
        and the six around it when they are shown; a larger Scale whole)."""
        doc = self.doc
        base = os.path.splitext(self.display_name.replace(" (imported)", ""))[0]
        where = [self.level_name()] if self.level_name() else []
        if doc.sheet.scale > 0:
            where.append(f"{doc.scale_name()} {doc.sheet.focus[0]},{doc.sheet.focus[1]}")
        elif doc.sheet.scale != doc.top_scale:
            where.append(doc.scale_name())
        if where:
            base += " - " + ", ".join(where)
        choices = export_choices(self.settings.get("export"))
        got = ExportDialog(self.root, self, choices, self.visible_area(), self._export_what(),
                           self.renderer.elevation_shading,
                           (self.other_routes_var.get(), self.other_portals_var.get())).show()
        if got is None:
            return
        shading = got.pop("shading")
        others = (got.pop("other_routes"), got.pop("other_portals"))
        self.settings.set("export", got)
        jpeg = got["format"] == "jpeg"
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Export image", defaultextension=".jpg" if jpeg else ".png",
            initialfile=base, filetypes=[("JPEG image", "*.jpg *.jpeg")] if jpeg else
            [("PNG image", "*.png")])
        if path:
            self.require_pillow(lambda: self._export_png(
                path, dict(got, shading=shading, other_routes=others[0],
                           other_portals=others[1])))

    def _export_what(self):
        """The Export dialog's first line: which Level and Scale the image shows."""
        doc = self.doc
        level = f"{self.level_name()}, " if self.level_name() else ""
        if doc.sheet.scale > 0:
            f = doc.sheet.focus
            around = (" and the six around it" if not doc.hide_around else "")
            return (f"Exports {level}{doc.scale_name()}: the "
                    f"{doc.scale_name(doc.sheet.scale - 1)} hex ({f[0]}, {f[1]}){around}.")
        return f"Exports {level}the {doc.scale_name()} Scale, whole."

    # ------------------------------------------------------------ image layers (8.15)
    def import_image(self):
        """File > Import Image... and the Layers section's Add image...: add a picture as
        an image layer, fitted over the part of the map on screen. Paint only, like
        adding a Level; needs Pillow (offered if missing)."""
        if not self.doc.allows(EDIT_LEVELS):
            self.explain_blocked(EDIT_LEVELS)
            return
        self.require_pillow(self._import_image)

    def _import_image(self):
        path = filedialog.askopenfilename(parent=self.root, title="Import Image",
                                          filetypes=PHOTO_TYPES)
        if not path:
            return
        try:
            asset, data, pixels = import_image(path)
        except Exception as exc:  # anything Pillow raises for a file it can't use
            messagebox.showerror("Import Image", f"Could not use this image:\n{exc}",
                                 parent=self.root)
            return
        self.add_image_layer(os.path.splitext(os.path.basename(path))[0], asset, data, pixels)

    def add_image_layer(self, name, asset, data, pixels):
        """Add a stored picture as an image layer over the map on screen, and pick it."""
        doc = self.doc
        iid = doc.add_image(name, asset, data, pixels, fit_place(pixels, self.visible_map_box()))
        self.layers_panel.pick_image(iid)
        under = doc.level(doc.sheet.level).name
        self.flash_status(f"Added the image “{doc.image_layer(iid).name}” under {under}, "
                          "whose paint draws over it. To place it, drag it on the map (a "
                          "corner resizes it, the round knob turns it). Esc goes back to the "
                          "Level.", 9000)
        return iid

    def visible_map_box(self):
        """The part of the map on screen, in base Scale hexes (where images are placed):
        the screen and the hexes' bounds overlapping, or the screen if they don't."""
        mv, doc = self.map_view, self.doc
        size, (ox, oy) = mv.view.size, mv.view.origin
        w, h = max(1, mv.canvas.winfo_width()), max(1, mv.canvas.winfo_height())
        f = UNIT * size / doc.hex_size_of(doc.sheet.scale)
        sx0, sy0, sx1, sy1 = -ox, -oy, w - ox, h - oy
        pts = [hex_to_pixel(q, r, size, mv.view.pointy) for q, r in doc.view_set]
        if pts:
            gx0, gy0 = min(p[0] for p in pts) - size, min(p[1] for p in pts) - size
            gx1, gy1 = max(p[0] for p in pts) + size, max(p[1] for p in pts) + size
            x0, y0, x1, y1 = max(sx0, gx0), max(sy0, gy0), min(sx1, gx1), min(sy1, gy1)
            if x1 > x0 and y1 > y0:
                sx0, sy0, sx1, sy1 = x0, y0, x1, y1
        return sx0 / f, sy0 / f, sx1 / f, sy1 / f

    def missing_images(self):
        """The pictures of image layers that can't be shown: not in the map, or not
        readable."""
        doc = self.doc
        return {im.asset for im in doc.images
                if im.asset not in doc.image_data} | self.image_tiles.missing

    def image_picked(self, iid):
        """An image layer was picked in Layers (None: back to the working Level): its
        handles show on the map (8.16)."""
        self.map_view.handles.draw()
        if iid is None:
            return
        im = self.doc.image_layer(iid)
        if not self.doc.image_on_scale(im):
            where = self.doc.scale_name(self.doc.image_home(im))
            self.flash_status(f"Picked the image “{im.name}”. It shows only on the {where} "
                              "Scale (View > Show Images on Other Scales is off).", 8000)
        elif im.locked:
            self.flash_status(f"Picked the image “{im.name}”. It is locked: untick Lock in "
                              "Layers to move it. Esc goes back to the Level.", 8000)
        else:
            self.flash_status(f"Picked the image “{im.name}”: drag it on the map to move it, "
                              "a corner to resize it, the round knob to turn it. Esc goes "
                              "back to the Level.", 8000)

    def visible_area(self):
        """The part of the map in the window, in hex-size-1 map units (for export)."""
        mv = self.map_view
        size, (ox, oy) = mv.view.size, mv.view.origin
        w, h = max(1, mv.canvas.winfo_width()), max(1, mv.canvas.winfo_height())
        return (-ox / size, -oy / size, (w - ox) / size, (h - oy) / size)

    def _export_png(self, path, choices=None):
        """Write the image with the Export dialog's choices (by default the ones saved,
        with Elevation shading as the View menu has it)."""
        # Imported here, not at the top: Pillow may only just have been installed.
        from ..export import export_png
        if choices is None:
            choices = dict(export_choices(self.settings.get("export")),
                           shading=self.renderer.elevation_shading,
                           other_routes=self.other_routes_var.get(),
                           other_portals=self.other_portals_var.get())
        r = self.renderer
        clip = self.visible_area() if choices["area"] == "visible" else None
        shown = choices["levels"] == "shown"
        images = []   # "As shown" draws the image layers as the screen does (8.16)
        for layer, opacity, below in (self.doc.image_stack() if shown else ()):
            mips = self.image_tiles.mips_of(layer.asset, layer.crop)
            if mips is not None:
                images.append((layer, opacity, mips, lambda h, b=below: r.image_cover(h, b),
                               below <= r.work_index()))
        try:
            export_png(path, self.doc, export_hex_size(self.doc, choices, clip),
                       choices["labels"], self.coord_mode_var.get(), choices["gaps"],
                       self.photos.source, choices["shading"] and r.shadow_settings,
                       choices["format"],
                       choices["quality"], choices["icons"], choices["markers"],
                       r.shown_color if shown else None, r.covered if shown else None, clip,
                       images, r.other_layers() if shown else (),
                       (choices.get("other_routes", self.other_routes_var.get()),
                        choices.get("other_portals", self.other_portals_var.get())))
        except Exception as exc:  # report anything Pillow raises
            messagebox.showerror("Export failed", f"Could not export the image:\n{exc}",
                                 parent=self.root)
            return
        messagebox.showinfo("Export complete", f"Saved image to:\n{path}", parent=self.root)

    def require_pillow(self, action):
        """Run action now if Pillow is available, otherwise offer to install it first."""
        if deps.pillow_available():
            action()
            return
        if messagebox.askyesno("Pillow needed", "This feature needs Pillow. Install it now?",
                               parent=self.root):
            def then():
                self.after_pillow_installed()
                action()
            self.install_pillow(then)

    def after_pillow_installed(self):
        """Photo fills, image layers and pattern pictures can be drawn now: redraw with
        them."""
        self.photos.reset()
        self.image_tiles.reset()
        pattern_draw.reset()   # 11.14: pictures, not canvas lines
        self.map_view.redraw()
        self.refresh_palette_ui()
        self.layers_panel.refresh()

    def install_pillow(self, on_success):
        if self._install_dialog is not None and self._install_dialog.winfo_exists():
            self._install_dialog.lift()
            return
        self._install_dialog = PillowInstallDialog(self.root, self.px, on_success)
        self._install_dialog.start()

    def menu_install_pillow(self):
        if deps.pillow_available():
            messagebox.showinfo("Pillow", f"Pillow is already installed ({deps.pillow_version()}).",
                                parent=self.root)
            return

        def done():
            self.after_pillow_installed()
            messagebox.showinfo("Pillow installed",
                                f"Pillow {deps.pillow_version()} is installed. PNG export is ready.",
                                parent=self.root)
        self.install_pillow(done)

    # ------------------------------------------------------------ help and quit
    def show_help(self):
        if self.help_window is not None:
            self.help_window.lift()
            return
        self.help_window = HelpWindow(self)

    def show_rule_syntax(self):
        """Help > Auto-tag Rule Syntax: how rules are written in Advanced mode (7.14)."""
        win = self.syntax_window
        if win is not None and win.winfo_exists():
            win.lift()
            return
        self.syntax_window = HelpWindow(self, "Auto-tag rule syntax", lambda: SYNTAX_HELP,
                                        "syntax_window")

    def help_text(self):
        """Help > Controls, built from the current shortcuts."""
        mac = self.is_mac
        picker_keys = " and ".join(display(k, mac) for k in light_keys(self.shortcuts.layout))
        lines = [
            "Mouse",
            "  Left click: use the current tool",
            "  Left drag: paint / stamp icons / erase (pans with Select)",
            f"  {ACC}+click: add or remove a hex from the selection",
            f"  {ACC}+drag with Select: add every hex the drag passes over",
            f"  Shift+drag: box-select ({ACC}+Shift+drag adds)",
            "  Double-click: open the hex in a details window",
            f"  {ALT}+click: see the hex at the next smaller Scale (not with Erase)",
            "  Right or middle drag: pan",
            "  Mouse wheel: zoom around the cursor",
            "  Shift+click with the Swatch Tool: fill the connected area of the same color",
            "  Shift+wheel with the Swatch Tool: the previous (up) or next (down) swatch",
            "  Shift+wheel with the Icon Tool: the previous or next icon in its strip",
            "  Drag the hover window by its header",
            "  Shift+click with the Icon Tool: remove an icon",
            "  Drag an icon from the Icon Tool's strip onto the map: place it there",
            "  Move tool: drag a hex, or the selection, to a new place; when you let go,",
            f"    nothing held moves it, Shift swaps it with the hexes there, {ACC} duplicates",
            "    it; Esc cancels",
            "  Route Tool: drag to draw a route in the style picked in its strip (the",
            "    route palette picked beside it), Between hexes (corner to corner along the",
            "    edges) or Through hexes (center to center); going back takes the last point",
            "    off; start on a route's end to extend it, end on another route's end to",
            "    join them; Shift+wheel: the previous or next style; Esc cancels; the route",
            "    under the pointer lights up (a quarter of a hex either side counts);",
            "    right-click a route: Rename..., Change style. Erase deletes routes",
            "  Portal Tool: click a hex, then another, for a portal between them, Two-way",
            "    or One-way (from the first to the second), with the marker in its options;",
            "    a line follows the pointer after the first click; change Level between",
            "    the clicks for a portal across Levels; Esc cancels",
            "  An image picked in Layers: drag it to move it, a corner to resize it (Shift",
            "    keeps its shape), the round knob to turn it (Shift: 15 degree steps); Esc",
            "    goes back to the Level",
            "  Crop mode (Crop in Layers, or double-click the picture): drag a black bar",
            "    to move that side or corner, inside the frame to slide it; Enter, Crop",
            "    or a click outside the picture keeps the crop, Esc goes back",
            "  View > Elevation Shading...: click a side, a corner or the middle of a",
            "    light picker, or drag its sun there; with the picker focused, "
            f"{picker_keys} step",
            "    the light counterclockwise and clockwise",
            "  Erase: click erases paint (with the tags and icons its color brings);",
            f"    {ACC} changes nothing",
            "    Shift+click: the hex's own icons (with the tags they bring)",
            f"    {ALT}+click on a route: deletes the whole route; {ALT}+drag: erases the",
            "      sections of routes it crosses; hexes stay (the route lights up first)",
            f"    {ACC}+{ALT}+click: paint and icons (name, notes and hand tags stay)",
            f"    {ACC}+Shift+{ALT}+click: everything, leaving a blank hex (hand tags, name,",
            "      notes, fields, attachment, Keep and Block, portals), and every route",
            "      touching it, whole",
            "",
            f"Keyboard: the {LAYOUT_NAMES[self.shortcuts.layout]} layout "
            "(change keys and layout in Edit > Shortcuts...)",
        ]
        for group in GROUPS:
            rows = [(self.shortcuts.label(cid, mac, ", "), label)
                    for cid, label, g, _ in COMMANDS if g == group]
            rows = [r for r in rows if r[0]]
            if not rows:
                continue
            lines.append(f"  {group}")
            lines += [f"    {keys}: {label}" for keys, label in rows]
        if RESERVED:
            free = ", ".join(sorted({display(k, mac) for k in RESERVED}))
            lines += ["", f"Kept free for commands still to come: {free}."]
        return "\n".join(lines)

    def show_about(self):
        messagebox.showinfo("About", (
            f"{APP_TITLE}\n\n"
            "Make hex maps for worldbuilding, hex crawls and board games.\n\n"
            "Coordinates use the axial / cube system (q, r, s with q + r + s = 0).\n"
            "Offset coordinates use odd-r for pointy-top and odd-q for flat-top grids.\n\n"
            f"Your tag library and settings are kept in:\n{os.path.dirname(self.library.path)}"),
            parent=self.root)

    def _save_settings(self):
        s = self.settings
        # Right after full screen the window manager may not have put the window
        # back yet, so the size from before full screen is the one to keep.
        normal = self.fullscreen.normal_window()
        if normal is not None:
            zoomed, size = normal[0] == "zoomed", list(normal[1:])
        else:
            try:
                zoomed = self.root.state() == "zoomed"
            except tk.TclError:
                zoomed = False
            size = [self.root.winfo_width(), self.root.winfo_height()]
        if not zoomed:
            s.set("window_size", size)
        s.set("window_zoomed", zoomed)
        s.set("left_collapsed", self.left.collapsed)
        s.set("right_collapsed", self.right.collapsed)
        s.set("collapsed_sections", [t for t, sec in self.sections.items() if sec.collapsed])
        s.set("section_order", list(self.section_order))
        s.set("stashed", list(self.stash.stashed))
        s.set("popouts", {k: {"kind": p.kind, "geometry": p.window_geometry()}
                          for k, p in self.popouts.items() if p.kind})
        s.set("hover_visible", self.hover_visible_var.get())
        s.set("hover_position", self.map_view.hover_card.position())
        s.set("mode", self.mode)
        s.set("annotate_toolbar", self.annotate_bar.state())
        s.set("annotate_details", self.annotate_details_var.get())
        s.save()

    def quit(self):
        showcase = self.mode == SHOWCASE
        if showcase:
            # Leave full screen first, so the Save prompt is in plain view and the
            # window size saved is the normal one. Cancelling goes back to Showcase.
            self.set_mode(self._showcase_from)
        if not self.confirm_discard():
            if showcase:
                self.set_mode(SHOWCASE)
            return
        self._save_settings()
        if self._install_dialog is not None and self._install_dialog.winfo_exists():
            self._install_dialog.job.cancel()
        if self.details_window is not None:
            self.details_window.close()
        if self.icon_editor is not None:
            self.icon_editor.close()
        self.root.destroy()



class HelpWindow(tk.Toplevel):
    """Help > Controls: the mouse controls and every current shortcut. It follows
    shortcut changes while it is open. Also shows other help text (the rule syntax);
    `slot` is the app attribute that holds the window."""

    def __init__(self, app, title="Controls", text=None, slot="help_window"):
        super().__init__(app.root)
        self.app = app
        self.text_fn = text or app.help_text
        self.slot = slot
        px = app.px
        self.title(title)
        self.configure(bg=theme.PANEL)
        self.transient(app.root)
        f = ttk.Frame(self, padding=px(12))
        f.pack(fill="both", expand=True)
        ttk.Button(f, text="Close", command=self.close).pack(side="bottom", anchor="e",
                                                             pady=(px(8), 0))
        self.text = tk.Text(f, wrap="word", bg=theme.FIELD, fg=theme.FG, relief="flat",
                            font=app.fonts.ui, padx=px(10), pady=px(8), highlightthickness=0)
        bar = ttk.Scrollbar(f, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self.refresh()
        center_window(self, app.root, (px(520), px(620)))

    def refresh(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.text_fn())
        self.text.configure(state="disabled")

    def close(self):
        setattr(self.app, self.slot, None)
        self.destroy()
