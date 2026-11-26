# The system icons

Every fixed-color icon of Hexplore's own interface (the panel header and stash
buttons, the + hexagon, fold and scroll arrows, grips, the resize corner, Air and
Void, the swatch ring, the icon thumbnail's hex and dot,
the Layers eyes, the checklist boxes, the handles' knob, the no-color chip, the
descriptions' "i" and the Route Tool's picked-style frame) is an image in this folder,
and so are the small parts of Tk's own widgets (checkboxes, radio buttons, the dropdown
arrow, scrollbar and spinbox arrows: the `ttk-` ids) and the app icon.

Shapes in a color you choose (the swatch hexagons, tag swatches, the Overlays legend,
the current-color chip) can't be files: the app draws those smooth itself
(`hexmap/ui/smooth.py`).

- `svg/<id>.svg` is the source, at its real size at 100% display scale.
  `svg/<id>--state2.svg` is its second look, where it has one: under the pointer
  (buttons, the "i"), chosen (Air, Void, an icon thumbnail).
- `png/<id>@<percent>.png` are made from the SVGs at 100, 125, 150, 175, 200 and
  250%. The app reads only these (Tk shows PNG with smooth, partly see-through
  edges, with no extra library) and picks the size nearest Windows' display scale.
- `icons.json` gives each id's size at 100% (width, height).

The first set was drawn from the app's own Stage 8 drawing code, so the icons look
as they did, only smooth. The ids are those of the icon pack made for the redesign
(`claude/system-icons.md`, less `tag-chip-pin`, which went with the Tag Stamp in
Stage 10), plus Stage 9's: `chevron-<direction>-12` and `-10` (the
smaller arrows), `swatch-ring`, `icon-thumb` and
`icon-thumb-dot` (the hex and the dot apart), `knob`, `info`, `path-picked` and the
`ttk-` ids (`ttk-check`, `-on`, `-mixed`, `-disabled`, `-on-disabled`; the same for
`ttk-radio` without `-mixed`; `ttk-combo-arrow`, second look disabled;
`ttk-scroll-up/down/left/right` and `ttk-spin-up/down`, second look under the pointer).

`svg/app-icon.svg` (64 x 64) is the app icon: the script renders it at 16, 24, 32, 48,
64, 128 and 256 pixels as `png/app-icon-<size>.png`, which the window uses;
`launcher/build.md` says how to remake `launcher/hexmap.ico` from them.

## Replacing an icon

1. Save the new design over `svg/<id>.svg` (and `svg/<id>--state2.svg` if it has a
   second look), at the same size: `width` and `height` in pixels, as in
   `icons.json`.
2. Make the PNGs. On Windows, in a Command Prompt in the Hexplore folder:

       py -m pip install resvg_py
       py dev-tools\build_ui_icons.py

   (The first line is needed once.) The script tells you about any SVG whose size
   isn't its id's.
3. Start Hexplore. Nothing else changes: no code to edit.

A missing PNG doesn't stop the app: it uses another size of the same icon, or a
plain grey box, and notes it in the log.

## Themes (Stage 10)

The icons are drawn in Claude Classic's colors (Stage 9's look): the muted grey
`#8b93a3`, the text's `#e6e9ef`, the accent `#5b8cff`, white on the accent, and the
fields', buttons', borders' and panels' greys (`hexmap/themes.py`, `CLASSIC_COLORS`).
With any other theme the app recolors each PNG as it reads it, in pure Python
(`hexmap/ui/recolor.py`): a pixel in one of Claude Classic's role colors takes that
role's color in the theme, a pixel between two of them (where two colors meet at an
edge) takes the same mix of the theme's two, and see-through edges stay as they are.
The recolored images are kept per theme, so switching back and forth costs nothing
more. Icons flattened onto a background (`icon_image(..., bg=...)`) are flattened onto
the theme's color.

- **To draw a new icon or redesign one:** use Claude Classic's colors for the parts
  that should follow the theme. Nothing needs marking in the SVG; run
  `dev-tools/build_ui_icons.py` as above.
- **Colors that keep their look in every theme:** any color that is no role's (Air's
  sky blue `#8fc1e3`, Void's grey rim `#6b7280`, the app icon's yellow and teal), and
  every color of the icons listed in `recolor.FIXED` (`air`, `void`). The app icon is
  read straight from its PNGs and never recolored.
- Two colors of the set are mixes of roles rather than roles: `#3a5aa8` (the kept
  tick, `check-kept`: the accent 45% of the way to the panels) and `#2a3140` (the icon
  thumbnail's hex: the buttons 4% of the way to the accent); `recolor.EXTRA` lists them.
