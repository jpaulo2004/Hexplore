"""The Icons section. Its icons moved to the Icon Stamp's strip on the toolbar (8.09);
the section says which icon the stamp holds, keeps "Stamp at the hex center", and has
"Link icon to tag" (8.10): pick an icon from any icon palette and tick the tags it
carries."""

import tkinter as tk
from tkinter import ttk

from .menu_icons import icon_menu_image
from .widgets import Description


class IconPanel:
    def __init__(self, parent, app):
        self.app = app
        px = app.px
        row = ttk.Frame(parent)
        row.pack(fill="x")
        self.stamp_title = ttk.Label(row, text="", style="Sub.TLabel")
        self.stamp_title.pack(side="left")
        self.stamp_label = ttk.Label(row, text="")
        self.stamp_label.pack(side="left", padx=(px(4), 0))
        ttk.Checkbutton(parent, text="Stamp at the hex center", variable=app.stamp_center_var,
                        takefocus=0).pack(anchor="w", pady=(px(2), 0))
        self.link_button = ttk.Menubutton(parent, text="Link icon to tag", takefocus=0)
        # Made when it opens, so it lists the icon palettes as they are now.
        self.link_menu = tk.Menu(self.link_button, tearoff=False, postcommand=self._fill_menu)
        self.link_button.configure(menu=self.link_menu)
        self.link_button.pack(anchor="w", pady=(px(6), 0))
        Description(parent, app, "icons.about", wrap=px(300),
                    text="Pick icons in the Icon Tool's strip, or drag one onto the map.",
                    more="Make your own with the strip's + or in Edit > Icon Palettes.... "
                         "Click or drag across hexes to stamp; Shift+click removes. An icon "
                         "dragged from the strip goes exactly where you drop it. An icon's "
                         "tags go to every hex with that icon.").pack(
            anchor="w", fill="x", pady=(px(4), 0))

    def _fill_menu(self):
        """The Icon Tool's icon first, then every icon palette's icons."""
        app, m = self.app, self.link_menu
        m.delete(0, "end")
        icon = app.doc.palette_icon(app.stamp_icon)
        # Each icon with its picture to the left of its name (10.04).
        if icon is not None:
            m.add_command(label=f"The Icon Tool's icon ({icon.name or icon.label()})...",
                          image=icon_menu_image(icon, app.px, m), compound="left",
                          command=lambda: app.link_icon_to_tags(app.stamp_icon))
            m.add_separator()
        for pal in app.doc.all_icon_palettes():
            sub = tk.Menu(m, tearoff=False)
            for i in pal.icons:
                tags = " (has tags)" if i.carried_tags else ""
                sub.add_command(label=f"{i.name or i.label()}{tags}...",
                                image=icon_menu_image(i, app.px, sub), compound="left",
                                command=lambda iid=i.id: app.link_icon_to_tags(iid))
            m.add_cascade(label=pal.name, menu=sub)

    def mark_selected(self):
        """Show the icon the stamp holds, and the keys that pick the Icon Tool."""
        icon = self.app.doc.palette_icon(self.app.stamp_icon)
        text = (icon.name or icon.label()) if icon else "none"
        if icon is not None and icon.keeps_position:
            text += " (keeps its position)"
        self.stamp_label.configure(text=text)
        keys = self.app.shortcut_text("tool.stamp")
        self.stamp_title.configure(text=f"Icon Tool ({keys}):" if keys else "Icon Tool:")
