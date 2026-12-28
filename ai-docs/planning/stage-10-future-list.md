# Stage 10 future list

The user's requests after Stage 9 handed back (2026-11-24), word for word, with the Q&A answers and what they mean for the Stage 10 brief. Started 2026-11-25 in a director chat. Stage 9's built state is in `claude/stage-9-handoff.md`; Stage 10's starting code is the user's unzipped `C:\Users\Paulo\Downloads\hexmap-stage9` (the folder exists, seen 2026-11-25).

Words: from here on the tools are named as in section 1. Where this list quotes Stage 9 (S9-n ids, the hand-off), "path", "Path tool", "link" and "Link tool" mean what Stage 10 calls routes, the Route Tool, portals and the Portal Tool.

## 1. Tool names (2026-11-25)

**The user's words:** "also rename 'Paintbrush' to 'Swatches' . 'icon stamp' to 'Icons'. and 'Tag Stamp' to 'Tags"

**Q&A (2026-11-25), the user's answers word for word:**
- *The tools Icons and Tags share names with the left panel's Icons and Tags sections; how should the app tell them apart?* "every other instance that refers to these tools should refer to them as the 'Icon Tool' and the 'Tag Tool'"
- *Should Path and Link follow the same pattern (Paths and Links)?* "Paths and Links is good... is there something else we could call these 2 tools?" The director pitched Paths, Lines or Routes for the Path tool, and Links, Passages, Connections or Portals for the Link tool. The user chose **"Routes"** and **"Portals"**.
- *Should the other renamed tools follow the "Icon Tool" rule too?* "Yes, all of them (Recommended)"
- *What should the lines the Route Tool draws be called?* "Routes everywhere (Recommended)"
- *Should links themselves be called portals too?* "Portals everywhere (Recommended)"

**Decided:**

| Stage 9 name | On the toolbar | Everywhere else |
|---|---|---|
| Paintbrush | **Swatches** | **the Swatch Tool** |
| Icon Stamp | **Icons** | **the Icon Tool** |
| Tag Stamp | (removed in section 11) | |
| Path | **Routes** | **the Route Tool** |
| Link | **Portals** | **the Portal Tool** |

- Select, Move and Erase keep their names.
- "Everywhere else" is every place the user reads a tool's name outside the toolbar's button: tooltips, the tool hint, the status bar and Annotate's notes, Help > Controls, Edit > Shortcuts' groups (Stage 9's "Tag Stamp tool" group becomes "Tag Tool"), menus, messages, undo labels, the README. The left panel's **Icons** and **Tags** sections keep their names; that is why the tools say "Tool" there.
- **The Tag Tool is removed** (section 11), so the Tags and "the Tag Tool" names above are not used. Nothing the user sees says Paintbrush, Icon Stamp, Tag Stamp, Tag Tool or brush.
- **Routes everywhere:** what Stage 9 calls paths are **routes** wherever the user reads them: route styles, route palettes (section 3), Edit > Route Palettes..., the New route style window, the "route" badge on the tags they give (and its tooltip, "From the route ..."), undo labels ("Draw route", "Extend route", "Join routes", "Cut route", "Delete route"...), Help.
- **Portals everywhere:** what Stage 9 calls links are **portals** wherever the user reads them: Hex details' Links section becomes **Portals** and its Link... button **Portal...**, portal markers and the default portal marker (7.18), one-way and two-way portals, the dialog that makes them, the Erase legend's "& everything else" chip, the hover window and the Showcase card, the Move tool's "portals follow". The developer words the verbs (Stage 9 says "linked") and logs it.
- **Keys:** changed by section 11: Move `4`, Erase `Q`, the Route Tool `W` (Southpaw `O`), the Portal Tool `E` (Southpaw `I`).
- **Internal names can stay**, as the `hexmap` package does: module names (`paths.py`, `link_tool.py`), map file keys (`paths`, `links`, `path_styles`) and settings keys, so maps and settings from Stage 9 open unchanged. Only what the user reads changes.

## 2. Deleting routes with Ctrl (2026-11-25; superseded by section 9)

**Superseded the same day:** the user moved all route erasing into the Erase tool (section 9). The Route Tool keeps none of the Ctrl gestures below, nor Shift+drag, nor Delete in its right-click menu. This section is kept as the record of how the decision went.

**The user's words:**
- First: "is there a permutation of ctrl, shift, and alt that is not being used right now that could be used to delete paths instead?"
- Later the same day: "actually change ctrl+drag to delete only the path segments detected, im hesitant on this though, give me pros and cons..."

**What the director found** (from the Stage 9 hand-off and S9-44; the director chat couldn't open the Stage 9 code to check): Ctrl, Ctrl+Shift and Ctrl+Alt were unused by the Route Tool. The director advised against Alt (Alt+click dives; many Linux desktops move the window on Alt+drag), Alt+Shift (Windows switches the keyboard language with it) and Ctrl+Alt (AltGr on many Windows keyboard layouts).

**First pitch and answer:** *Ctrl+click deletes the whole route, Ctrl+drag every route it crosses?* "Yes, both (Recommended)"

**Then the user asked for pros and cons of Ctrl+drag deleting only the segments it crosses.** The director's summary: segments only never takes more than what lights up and is easy to predict on long rivers, but it is exactly what Shift+drag already does (S9-44), so the two would do the same; whole routes clear an area fast and differ from Shift, but brushing the tip of a long river deletes all of it (softened by the light-up before release, Esc and one undo). The director recommended whole routes or nothing.

**Q&A, the user's answers word for word:**
- *What should Ctrl+drag do?* "tell me all the shortcuts to interact with the route tool first and then we'll talk" (the director listed them: the table below)
- *With the Route Tool's controls in front of you, what should Ctrl+drag do?* "how about if the program detects an instantaneous ctrl+click on one spot it deletes the whole route, but if it detects a ctrl+drag it only deletes the sections directly touched"

**Decided for a while (replaced by section 9):**
- **Ctrl+click** (a press and release on one spot, without moving past the drag threshold) on a route deletes the **whole route**. One undo step, "Delete route".
- **Ctrl+drag** deletes **only the segments it directly touches**: they light up in the erase color as the drag passes, and go on release. Esc cancels. One undo step ("Cut route" / "Cut routes").
- Ctrl+drag now does what Shift+drag does (S9-44); both stay. The developer chooses the drag threshold (how far the pointer may move and still count as a click) and logs it.
- On macOS Ctrl is Cmd, as for the app's other Ctrl gestures, so it doesn't clash with the Mac's Ctrl+click for right-click. Southpaw needs no mirror: Ctrl is on both sides of most keyboards.
- The tool hint and Help > Controls say so. The developer checks the Stage 9 code first; if Ctrl turns out to be used with this tool after all, it logs what it changed.

**Every Route Tool control after Stage 10** (with section 9: the Route Tool only draws):

| Control | What it does |
|---|---|
| `W` (Southpaw `O`; section 11) | Picks the Route Tool |
| Drag | Draws a route: Between hexes snaps corner to corner, Through hexes center to center; going back over the last point takes it off (part of drawing, kept); letting go finishes it (one undo step) |
| Drag from a route's end | Extends that route, in its own style and kind |
| Drag onto another route's end | Joins the two (same kind only) |
| Esc while dragging | Cancels |
| Right-click a route | Its name, Rename..., Change style (no Delete) |
| Right-drag or middle-drag | Pans |
| Wheel / Shift+wheel | Zooms / steps through the styles in the strip |
| Alt+click | Dives into a hex (the next smaller Scale) |
| Toolbar | Click a style to pick it; Between hexes / Through hexes; right-click a style for Edit style..., Rename..., Delete (the style, not routes); the + for a new route style; the route palette dropdown (section 3) |
| Ctrl+Z / Ctrl+Y | Undo / redo |

Gone from the Route Tool (Stage 9 had the first two): Shift+drag (cut), right-click > Delete, and the Ctrl+click and Ctrl+drag decided above. Shift+drag, Ctrl+click, Ctrl+drag, Ctrl+Shift and double-click are free with the Route Tool again.

## 3. Route palettes, like the Swatch Tool's (2026-11-25)

**The user's words:** "also, i want the path tool to have palettes in the same way that the paintbrush has..."

**Q&A (2026-11-25), the user's answers word for word:**
- *Which built-in path palettes should it start with?* (Pitched: four matching terrain; Overworld and Underground; or one "Basic Paths".) "Overworld and Underground Two palettes: today's River, Stream, Road and Trail, plus a few cave paths (for example an underground river, a tunnel and a mine track).... think of some more... make sure to include muted mirrors for each"
- *Which path styles should they hold?* The director pitched six new overworld styles (Canal, Great road, Sea route, Wall, Border, Cliff) and eight underground ones (Underground river, Tunnel, Mine track, Crawlway, Rope bridge, Ledge, Collapsed passage, Fungal trail). The user: "the following are approved: Overworld Paths (Muted Overworld Paths: the same, muted colors) River, Stream, Road, Trail today's four Canal straight blue line, between hexes Sea route dashed pale line, through sea hexes Wall thick dark grey, straight, between hexes  Underground Paths (Muted Underground Paths: the same, muted colors) Underground river dark teal, wavy, between hexes Tunnel grey-brown with a border, through hexes Mine track dashed, straight, through hexes Crawlway thin dashed squeeze, through hexes Rope bridge dashed tan, straight, over a chasm Collapsed passage dashed grey (blocked), through hexes"
- Left out (pitched, not approved): Great road, Border, Cliff, Ledge, Fungal trail.

**Decided:**
- **The Route Tool's options row works like the Swatch Tool's:** a route palette dropdown, the strip of that palette's route styles with the + hexagon at the end, then (as in Stage 9) a divider and the Between hexes / Through hexes switch.
- As the Swatch Tool's palettes do:
  - built-in palettes are read-only; the + on a built-in's strip offers an editable copy first (8.08);
  - the user's own route palettes are kept for every map (in `user_data/`, as palettes are), and maps carry copies of the palettes they use (S3-2);
  - **Edit > Route Palettes...** is the manager, like Edit > Palettes: make, rename, duplicate, reorder and delete palettes, and add, edit, reorder and remove the route styles in them. It takes over from Stage 9's Edit > Path Styles.... The New route style window (9.14) stays for making or editing one style;
  - Shift+wheel steps through the strip of the palette on show (9.04);
  - making and editing route palettes is Paint's only, as palette editing is (S4-17); drawing routes works in Paint and Annotate.
- The styles the user made in Stage 9 (`user_data/path_styles.json`) move into a palette of the user's own (for example "My Routes", as Stage 8 put old icon presets in "My icons"). Routes already drawn keep their looks. The developer chooses the details and logs them.
- **The four built-ins**, in this order in the dropdown, with **Overworld Routes** picked to start (the user's preview said "Overworld Paths"; with routes everywhere it is "Overworld Routes"):
  1. **Overworld Routes**
  2. **Muted Overworld Routes**
  3. **Underground Routes**
  4. **Muted Underground Routes**
- **Each muted palette mirrors its twin** (standing rules section 3): the same styles, names, order, tags, widths, lines, shapes, borders and placements; only the colors differ.
- **Overworld Routes** (and its muted mirror):

| Style | Look | Placement |
|---|---|---|
| River, Stream, Road, Trail | Stage 9's four, as they are (S9-41) | Between hexes |
| Canal | a straight blue line | Between hexes |
| Sea route | a dashed pale line | Through hexes (across sea hexes) |
| Wall | thick dark grey, straight | Between hexes |

- **Underground Routes** (and its muted mirror):

| Style | Look | Placement |
|---|---|---|
| Underground river | dark teal, wavy | Between hexes |
| Tunnel | grey-brown with a border | Through hexes |
| Mine track | dashed, straight | Through hexes |
| Crawlway | a thin dashed squeeze | Through hexes |
| Rope bridge | dashed tan, straight, over a chasm | Through hexes (the pitch gave no placement; the developer can change it and log it) |
| Collapsed passage | dashed grey (blocked) | Through hexes |

- Exact colors and widths: the developer chooses them to sit with Stage 9's four (S9-41), the muted ones in the spirit of Muted Terrain and Muted Underground, and logs them.

## 4. A thicker click zone for routes (2026-11-25)

**The user's words:** "also make the hitbox for clicking paths much thicker, give me a mockup"

The director showed an interactive mockup (a river between hexes and a road through hexes, four zone widths at two zooms). **The user's answer:** "A quarter of a hex (Recommended)"

**Decided:**
- A route counts as under the pointer within **a quarter of a hex** of its line on each side (measured from the line's edge), **never less than 10 pixels** at 100% display scale (`app.px`), so it grows when zooming in and stays usable when zoomed out. Stage 9's was about 6 px (S9-44).
- It is used by everything that picks a route: Erase's Alt+click and Alt+drag (the sections within the zone of the drag's track; section 9), the Route Tool's right-click, and starting a drag on a route's end to extend it.
- **The route under the pointer lights up**: a light outline round its line while the Route Tool is active, and the erase color while Erase is active with Alt held (section 9), so the user sees what a click would take.
- Where two routes' zones overlap, the nearer line wins.
- Keep the speed targets: the hover test only looks at routes near the pointer.

## 5. Every swatch names its hexes (2026-11-25)

**The user's words:** "also ensure that all swatches have their names appear on the hover window, the underground palettes dont have their names show up as the placeholders..."

**The cause** (found by the director): the default placeholder template is `{biome:3} | {biome:2} | Hex` (S5-19), so names come from tags under "biome"; Stage 9 put the cave tags under a new top-level "underground" tag (S9-35), so a cave hex falls through to "Hex".

**Q&A:** *A hex painted with Air or Void would be named "Air" or "Void"; is that right?* "Name them Air and Void (Recommended)"

**Decided:**
- A new placeholder, **`{swatch}`**: the name of the swatch the hex is painted with (in any palette, built-in or the user's own; Air and Void included). A hex with no swatch (a Custom... color, or no paint) gives nothing, so the template's next alternative is used.
- The default template becomes **`{biome:3} | {biome:2} | {swatch} | Hex`**, so overworld hexes keep the names they have today and every other swatch names its hexes.
- The user's saved default template (`settings.json`, "placeholder") gets `{swatch}` once, the same way, if it is Stage 9's default; if the user changed it, the developer adds `{swatch}` before its last plain-text alternative, or leaves it, and logs which.
- The Placeholder Names window's syntax help and preview know `{swatch}`; Title Case applies as for tag names. The developer decides whether Find matches names that come from `{swatch}` (S5-21 matches only names from tags) and logs it.
- Placeholders show wherever names show (the hover window, the Showcase card, window titles, Find).

## 6. The hover window: folds and a new order (2026-11-25)

**The user's words:** "also within the hover window, allow minimization of the tags and coordinates (seperately) so it should look like '[triangle] Tags' and '[triangle] Coordinates' or something like that, give me a mockup of this"

The director showed a mockup with three styles for a folded row (just the title, title and count, title and summary), then one in the new order.

**Q&A, the user's answers word for word:**
- *What should a folded row show?* "just the title, also elevation and obstructed view should be held within tags. also the description'Damp, and the walls echo.' should appear directly beneath the name of the swatch. then the coordinates should appear below and the tags below that"
- *That line is the hex's own notes; swatches have no descriptions. What goes under the name?* "The hex's notes"
- *Where do the other fields and the icons go?* "before i answer this, are fields not a kind of tag?" (The director explained: a tag can bring fields with it, and a hex keeps its own values in them; a hex can also have fields no tag gives; Elevation and Obstructed View? are standard fields whose values come from terrain tags. So most fields come from tags, but they are values, not tags.) Then: "just rename 'Tags' to 'Tags & Fields' put icons in their own foldaway at the bottom"

**Decided: the hover window, top to bottom:**
1. **The name** (a placeholder in muted italic, as now).
2. **The hex's notes**, directly under the name (shortened as now). The attachment line follows the notes (a director's choice; the developer can place it elsewhere and log it).
3. **▸ Coordinates**: the coordinates line.
4. **▸ Tags & Fields**: the tag lines (with "[from World]" and "[route: ...]" as now), then **Elevation** and **Obstructed View?**, then every other field. The "+N more" limits stay.
5. **▸ Icons**, at the bottom: the icons line.

- Each of the three folds separately with a triangle; a folded one shows **just its title** (no count, no summary).
- Folds are remembered between sessions, and are the same in the floating and the docked hover window (8.03).
- A click on a fold row folds it; it never reaches the map or the current tool.
- Anything else the hover window shows today (for example the paint line) goes where it fits best; the developer decides and logs it.
- The Showcase card keeps its own layout unless the user asks.

## 7. Layers and Scales as separate sections (2026-11-25)

**The user's words:** "also, seperate layers and scales into their own sections on the leftside window"

Sent during the same turn, with a screenshot of the Scales part of the Layers section (the Scales list with "Base", Rename..., Size..., Add larger, Add smaller, Remove largest, Remove smallest, the "Alt+click a hex to see it at the next smaller Scale." note, the fold header reading "Advanced   big hexes around shown", and the checkbox "Show the big hexes around"): "here where the line says 'Advanced   big hexes shown around' .... just shorten it to 'Advanced' even if 'Show the big hexes around' is on or off... we're just trying to declutter here"

**Decided:**
- **Scales** becomes its own left-panel section, right after **Layers**, open by default. It takes everything in the screenshot: the Scales list, Rename..., Size..., Add larger, Add smaller, Remove largest, Remove smallest, the Alt+click note and the Advanced fold.
- It has its own stash and pop-out buttons and its own stash symbol (a new icon id: add it to `claude/system-icons.md` from the hand-off).
- **Layers** keeps the Levels and the image layers.
- The user's saved section order gets Scales after Layers once; after that, their own arrangement is kept. View > Reset Panel Layout includes it.
- **The Advanced fold's header says just "Advanced"**, whether "Show the big hexes around" is on or off. No summary after it.

## 8. Themes: purple by default, more schemes, an editor (2026-11-25)

**The user's words:** "also, make the base ui design some form of purple, pitch me a bunch of different purple color schemes."

The director pitched eight purple schemes beside today's look (Amethyst, Indigo dusk, Plum, Ube, Lavender fog, Midnight velvet, Twilight, Grey and violet), drawn as small sketches of the app.

**Q&A, the user's answers word for word:**
- *One scheme, or a theme menu?* "a theme menu within view > theme, but the default should be purple i like lavender fog the most"
- *Which schemes should the menu list?* "lavender fog, classic (call it Claude Classic) and pitch me 30 different color schemes to add... also add a color scheme editor"
- *How many colors should the editor ask for?* "Main colors, plus Advanced (Recommended)"
- *How much of the window should a theme color?* "Everything but your paint (Recommended)"

The director then pitched 30 more dark schemes (table below) in a gallery. **The user's picks, word for word** (sent from the gallery): "Add these schemes to View > Theme: Aurora, High contrast, Parchment night, Crimson, Rust, Charcoal and lime, Deep teal, Midnight navy, Nebula, Glacier"

**View > Theme lists twelve built-in themes**, in this order (the director's choice: the default, today's look, then the ten in the gallery's family order), then the user's own:
1. **Color No. 216-190-216** (the default; pitched as Lavender fog)
2. **Claude Classic**
3. Pink as Hell (pitched as Nebula)
4. Balaclavas Are Forever (pitched as Midnight navy)
5. Waterlogged Lab Coat (pitched as Glacier)
6. The Value of Teamwork (pitched as Deep teal)
7. Mann Co. Orange (pitched as Rust)
8. Team Spirit (pitched as Crimson)
9. The Bitter Taste of Defeat and Lime (pitched as Charcoal and lime)
10. A Distinctive Lack of Hue (pitched as High contrast)
11. Peculiarly Drab Tincture (pitched as Parchment night)
12. A Mann's Mint (pitched as Aurora)

The other 20 pitched schemes, and the first seven purples, are not built in; the user can make any of them with the theme editor from the colors below.

**Names from Team Fortress 2's paints (2026-11-25).** The user's words: "rename the color scheme names based on the team fortress 2 paints". The director matched each built-in theme to the paint closest to its look (the paint colors are from the game's paint list, checked on the TF2 wiki and the `tf2-enum` crate):

| Pitched as | Named | Paint color | Why |
|---|---|---|---|
| Lavender fog | **Color No. 216-190-216** | `#D8BED8` | pale lilac, like its accent |
| Nebula | **Pink as Hell** | `#FF69B4` | its hot pink accent |
| Midnight navy | **Balaclavas Are Forever** | `BLU #18233D` | its navy base |
| Glacier | **Waterlogged Lab Coat** | `BLU #839FA3` | its pale icy blue |
| Deep teal | **The Value of Teamwork** | `BLU #256D8D` | its deep teal |
| Rust | **Mann Co. Orange** | `#CF7336` | almost exactly its accent |
| Crimson | **Team Spirit** | `RED #B8383B` | its red accent |
| Charcoal and lime | **The Bitter Taste of Defeat and Lime** | `#32CD32` | its lime accent |
| High contrast | **A Distinctive Lack of Hue** | `#141414` | its near-black base |
| Parchment night | **Peculiarly Drab Tincture** | `#C5AF91` | its tan accent |
| Aurora | **A Mann's Mint** | `#BCDDB3` | its mint accent |

- **Claude Classic keeps its name** (the user named it themselves); "A Color Similar to Slate" (`#2F4F4F`) would fit it if the user wants it renamed too.
- Only the names change; each theme keeps its pitched colors.
- Paints not used: A Color Similar to Slate, A Deep Commitment to Purple, After Eight, Aged Moustache Grey, An Extraordinary Abundance of Tinge, Australium Gold, Dark Salmon Injustice, Drably Olive, Indubitably Green, Muskelmannbraun, Noble Hatter's Violet, Radigan Conagher Brown, The Color of a Gentlemann's Business Pants, Ye Olde Rustic Colour, Zepheniah's Greed, An Air of Debonair, Cream Spirit, Operator's Overalls.


**Decided:**
- **View > Theme** lists the themes; picking one redraws the window at once (as a monitor change does, `app.rescale`), and it is remembered in the settings.
- **Color No. 216-190-216 (pitched as Lavender fog) is the default**, for new users and, once, for the user's own settings (their Stage 9 look is Claude Classic).
- **Claude Classic** is today's look exactly (Stage 9's `theme.py`).
- **A theme colors everything but the user's paint:** panels, toolbar, buttons and controls, dialogs, the hover window, and the map's background behind the hexes. Swatch, tag, route and icon colors on the map never change.
- **The interface icons follow the theme:** the icon set (`assets/ui-icons/`, 9.17) is drawn in theme colors and flattened onto known backgrounds, so each theme needs its own colors there. The developer chooses how (for example recoloring the SVGs' theme colors when the PNGs are made or loaded) and keeps the icon redesign's swap-in (replace an SVG, run `dev-tools/build_ui_icons.py`) working.
- **The theme editor:** **View > Theme > Edit Themes...**, a manager like Edit > Palettes (new, duplicate, rename, delete); built-in themes are read-only, and editing one offers an editable copy (8.08). The editor asks for **five main colors (background, panels, text, accent, borders)**; the rest (fields, buttons, hover shades, muted and disabled text, the accent's hover, text on the accent) are worked out from them, and an **Advanced** fold lists every color for fine-tuning. A live preview shows the result. The user's themes are kept in `user_data/` for every map (maps don't carry themes).
- Text on the accent is dark where the accent is light (Color No. 216-190-216, and pale accents in the pitch). The developer checks that text stays readable in every built-in theme.

**Color No. 216-190-216**, pitched as Lavender fog (from the pitch; the developer works out the roles not listed, as the editor would, and logs them): background `#1c1a23`, panels `#25222e`, fields `#312d3c`, buttons `#393446`, button hover `#463f57`, borders `#3f394f`, text `#efecf6`, muted text `#ada6c0`, accent `#b59cff`, accent hover `#c9b7ff`, text on the accent `#1c1a23`.

**The 30 pitched schemes** (background, panels, fields, buttons, borders, text, muted text, accent; the ten built in are marked **built in**; the developer works out the other roles for them as for Lavender fog, with dark text on the light accents of High contrast, Charcoal and lime, Glacier and Aurora; their names come from TF2 paints, above):

| Name | Family | Colors |
|---|---|---|
| Orchid night | Purple | `#15101a` `#1e1726` `#2a2035` `#31263f` `#3a2e4a` `#f0e9f6` `#a898b8` `#c77dff` |
| Wisteria | Purple | `#18161f` `#211e2b` `#2c2839` `#343043` `#3c3750` `#eeebf5` `#a9a3c0` `#a78bfa` |
| Grape soda | Purple | `#140f1c` `#1d1528` `#291d38` `#312342` `#3a2a4f` `#f1eaf9` `#a593c0` `#e05cff` |
| Heather | Purple | `#1a171c` `#231f26` `#2e2932` `#36303b` `#3e3744` `#efe9f1` `#aea3b3` `#c49ad8` |
| Nebula | Purple, **built in** as Pink as Hell | `#0f0d1a` `#171427` `#211c37` `#282241` `#2f284e` `#ece8fb` `#9a92c4` `#ff6ec7` |
| Amethyst ice | Purple | `#13101c` `#1c1828` `#272137` `#2e2741` `#362e4c` `#eeeaf7` `#a097bb` `#67d8ef` |
| Deep sea | Blue | `#0b1218` `#111b24` `#192733` `#1e2e3c` `#24384a` `#e3eef6` `#8aa3b5` `#2fb4e8` |
| Midnight navy | Blue, **built in** as Balaclavas Are Forever | `#0d1020` `#141a2e` `#1d2540` `#232c4b` `#2a3457` `#e6ebfa` `#8f9bc0` `#5b9dff` |
| Glacier | Blue, **built in** as Waterlogged Lab Coat | `#121820` `#1a222c` `#232e3a` `#2a3644` `#314050` `#e8f1f8` `#98abbd` `#8fd3ff` |
| Steel | Blue | `#131517` `#1b1e21` `#25292d` `#2c3135` `#343a3f` `#e7eaed` `#949ca4` `#6fa8dc` |
| Storm | Blue | `#101418` `#181e24` `#212930` `#283139` `#2f3943` `#e5ebf0` `#91a0ad` `#f0b429` |
| Forest canopy | Green | `#0e140f` `#151d16` `#1e2a20` `#233226` `#2a3b2d` `#e6f0e7` `#93aa96` `#5fbf6f` |
| Moss | Green | `#13150f` `#1c1f16` `#272b1f` `#2e3325` `#363c2c` `#eef0e4` `#a2a88f` `#a3c45a` |
| Jade | Green | `#0c1513` `#121f1c` `#1a2c28` `#1f3530` `#253f39` `#e3f3ef` `#8db0a8` `#2ec4a0` |
| Deep teal | Green, **built in** as The Value of Teamwork | `#0b1516` `#112021` `#192d2f` `#1e3638` `#244043` `#e2f2f2` `#8bb0b1` `#46d0d4` |
| Swamp lantern | Green | `#121410` `#1a1d17` `#252a21` `#2c3227` `#343b2e` `#eceee5` `#a0a691` `#e0c341` |
| Ember | Warm | `#170f0c` `#211611` `#2e1f18` `#36251c` `#402c22` `#f6ebe5` `#b69c8e` `#ff7a3d` |
| Rust | Warm, **built in** as Mann Co. Orange | `#16110e` `#201914` `#2c221c` `#342821` `#3d2f27` `#f3ebe4` `#b0a091` `#d2693c` |
| Desert dusk | Warm | `#19140f` `#231c16` `#30271f` `#382e24` `#41352a` `#f6eee3` `#b8a68f` `#e8a85c` |
| Crimson | Warm, **built in** as Team Spirit | `#170c0f` `#211216` `#2e1a1f` `#361f25` `#40252c` `#f6e8eb` `#b8939b` `#e5484d` |
| Rosewood | Warm | `#181013` `#22171b` `#2f2026` `#37262d` `#402d35` `#f5e9ed` `#b79aa5` `#f07ca0` |
| Copper | Warm | `#141210` `#1d1a17` `#282420` `#302b26` `#38322c` `#f1ece6` `#aaa094` `#d98c4f` |
| Basalt | Neutral | `#0a0a0b` `#121214` `#1b1b1e` `#222226` `#2a2a2f` `#ececef` `#8f8f99` `#e6e6eb` |
| Graphite | Neutral | `#161616` `#1f1f1f` `#2a2a2a` `#323232` `#3a3a3a` `#ededed` `#a0a0a0` `#4fa3ff` |
| Charcoal and lime | Neutral, **built in** as The Bitter Taste of Defeat and Lime | `#121312` `#1a1c1a` `#242724` `#2b2e2b` `#333733` `#eceeec` `#9ba09b` `#b6f23a` |
| High contrast | Special, **built in** as A Distinctive Lack of Hue | `#000000` `#0a0a0a` `#141414` `#1c1c1c` `#5a5a5a` `#ffffff` `#c8c8c8` `#ffd400` |
| Parchment night | Special, **built in** as Peculiarly Drab Tincture | `#1a1712` `#24201a` `#302b23` `#38322a` `#423b31` `#f3ead9` `#b5a88e` `#c9a86a` |
| Ink and gold | Special | `#0f1014` `#16181e` `#1f222a` `#252933` `#2d313c` `#ebe9e4` `#9a9a9f` `#d4af37` |
| Sakura night | Special | `#17121a` `#201924` `#2c2231` `#34283a` `#3d2f44` `#f6ecf3` `#b79fb3` `#ff9ec4` |
| Aurora | Special, **built in** as A Mann's Mint | `#0e1218` `#151b23` `#1d2530` `#232d39` `#2a3544` `#e6edf3` `#8fa0b3` `#3ee0a9` |

**The first seven pitched** (not in the menu unless the user names them; same columns): Amethyst `#120f1a` `#1b1726` `#262035` `#2d263e` `#342c47` `#ece8f5` `#9d93b4` `#9d6bff`; Indigo dusk `#10111d` `#181a2b` `#22253b` `#282b44` `#2e314e` `#e7e8f6` `#9195ba` `#7b6cff`; Plum `#160f16` `#201620` `#2d1f2e` `#352537` `#3d2a40` `#f1e7f0` `#ad94ab` `#d264d9`; Ube `#17141a` `#211c24` `#2c2630` `#332c38` `#3a3240` `#ede6ee` `#a79ca9` `#b07cc6`; Midnight velvet `#110c19` `#1a1325` `#251b34` `#2c203e` `#33244a` `#efe9f7` `#a497bd` `#e2b04a`; Twilight `#13101b` `#1c1827` `#272136` `#2e2740` `#352d48` `#ebe7f4` `#9b92b3` `#3fc1b0`; Grey and violet: Claude Classic's colors with the accent `#8b5cf6`.

## 9. Erase takes over removing routes (2026-11-25)

**The user's words:** "also give me a mockup of the new erase tool and how it'll relate to routes... erasing routes should only happen in the erase tool. so like while in the erase tool, alt+click deletes a whole route and alt+drag deletes only sections of the route. any other erase feature relating to routes should be done away with"

The director pointed out that Alt already had a job in Erase (since Stage 7, S7-40: paint, tags and icons, leaving name and notes), and showed an interactive mockup of Erase's one-row legend with a Routes chip and a map where Alt+click and Alt+drag remove a river and a road.

**Q&A, the user's answers word for word:**
- *What happens to Alt's old job?* "Move it to Ctrl+Shift+Alt"
- *Should Ctrl+Alt ("everything") also delete the routes crossing the hex?* "erasing 'everything' should be moved to 'ctrl+alt+shift' but yes it should delete those routes"
- *Both jobs landed on Ctrl+Shift+Alt; which layout?* "Ctrl+Alt: paint, tags, icons (Recommended)"

**Decided: Erase's keys from Stage 10** (as changed by section 11, which took hand-added tags out of every combo but "everything"):

| Held | Erases | Lit chips |
|---|---|---|
| nothing (Ctrl is ignored) | paint, with the tags its color brings | Paint |
| Shift (Shift+Ctrl acts the same) | the hex's own icons, with the tags they bring | Icons |
| **Alt** (Shift+Alt acts the same) | **routes**: Alt+click on a route deletes the whole route; Alt+drag deletes only the sections it touches. Hexes are left alone. | **Routes** (new chip) |
| **Ctrl+Alt** | **paint and icons**, with the tags they bring (name, notes and hand-added tags stay) | Paint, Icons |
| **Ctrl+Shift+Alt** | **everything** on the hex (the old Ctrl+Alt, S7-42), hand-added tags included, **and every whole route that touches an erased hex** | all five |

- **Tags in Erase:** tags the user added by hand go only with "everything" (Ctrl+Shift+Alt). Tags that depend on something else go with it: a color's tags with its paint, an icon's with the icon, a route's with the route (as today). Stage 7's Ctrl (tags), Shift+Ctrl (icons and tags) and Ctrl+click on a small hex's inherited tags (S7-41) go; the Tags chip lights only with Ctrl+Shift+Alt, with a tooltip saying that tags a color, icon or route brings go with it.

- **Routes are erased only in Erase.** The Route Tool loses Shift+drag (cut), Delete in its right-click menu, and the Ctrl+click and Ctrl+drag from section 2. Deleting a Level or a Scale still deletes its routes (S9-42); deleting a route style still asks what happens to its routes (S9-48).
- **Alt+click vs Alt+drag:** a press and release on one spot (within the drag threshold the developer picks, as for clicks elsewhere) is a click and deletes the whole route under the pointer; anything longer is a drag, which marks in the erase color every section whose line is within the click zone (section 4) of the drag's track, and deletes them on release, splitting a route where a middle part goes (as S9-38's cut does). Esc cancels a drag. Each is one undo step ("Delete route", "Erase route sections").
- **With Alt held**, Erase shows no hex outline: the route under the pointer lights up in the erase color instead, using the quarter-hex click zone (section 4); nothing lights where no route is near.
- **Ctrl+Shift+Alt and routes:** "touches" means what route tags use (S9-39, `doc.paths_at`): a Through route touches the hexes it passes through, a Between route the hexes on both sides of its edges. Every such route of an erased hex is deleted whole, in the stroke's one undo step.
- **The legend** (9.03's one row): the chips **Paint, Icons, Tags, Routes, & everything else**, then the keys line, which the developer shortens to fit 1280 px, for example "Shift: icons  Alt: routes (click whole, drag sections)" and "Ctrl+Alt: paint and icons  Ctrl+Shift+Alt: everything". The chips follow the keys as they go down and up (8.12).
- **The hover outline's colors** (S7-43) follow the new keys: Ctrl's lilac and Shift+Ctrl's pink go; the developer picks Ctrl+Alt's and logs it (Ctrl+Shift+Alt keeps white).
- **Alt+click doesn't dive** with Erase (S7-09 already), so Alt is free for routes.
- Erasing routes works wherever drawing them does (Paint and Annotate), never in Showcase.
- On macOS Alt is Option and Ctrl is Cmd, as elsewhere. Southpaw needs no mirror: modifiers sit on both sides of most keyboards.
- **Known risks** for the developer to note under known issues: many Linux desktops move the window on Alt+drag, so Alt+drag may not reach the app there; on Windows, Ctrl+Alt is AltGr on some keyboard layouts (as it already was for Erase).
- Help > Controls, the tool hint and the tooltips say all this; the Stage 9 hand-off's "Mouse:" line changes to match.

## 10. Icon pictures in menus, and one tag checklist everywhere (2026-11-25)

**The user's words:** "when selecting an icon in the left panel, you should see an icon after hovering its respective palette.

also, when selecting the tag to assign to the icon, the menu that appears should be the same one as the one on the right hand menu used in hex details"

With two screenshots: (1) the Icons section's **Link icon to tag** menu: "The Icon Stamp's icon (Equals sign)...", then the palettes Shapes, Arrows, Monochrome, Letters & Numbers and Symbols, with the Shapes submenu listing Circle..., Square..., Triangle..., Diamond..., Hexagon..., Star..., Cross..., X..., Ring..., Crescent... and Line... as text only; (2) the **Link icon to tag** window for Triangle: "Tags "Triangle" (Shapes) carries:" over a flat list of tag paths (settlement, settlement > village, ..., biome > meadow), the note about the editable copy "Shapes (copy)", OK and Cancel.

**Q&A, the user's answers word for word:**
- *Should other windows that give something a set of tags use the Hex details checklist too?* "Everywhere (Recommended)"
- *Should the Link icon to tag window have Hex details' New..., Child..., Rename..., Edit..., Move... and Delete... buttons?* "Yes, the same buttons (Recommended)" (replaced in section 11 by ticks only)
- *Should other menus that list icons by name show their pictures?* "Every icon menu (Recommended)"

**Decided:**
- **Icon pictures in menus.** Every menu that lists icons by name shows each icon's picture to the left of its name: the Link icon to tag menu's palette submenus (Shapes, Arrows...) and its first item ("The Icon Tool's icon (Equals sign)...", section 1's words), Annotate's icon menu, and any other menu that names icons. The pictures are small (about the text's height, 16 px at 100% display scale), drawn smooth like the strip's thumbnails (9.17), and made once per palette and kept, so menus open as fast as today.
- **One tag checklist.** The Link icon to tag window uses **the same tag checklist as Hex details' Tags section**: the tag tree with tick boxes, folding branches and the same looks, **without** Hex details' New..., Child..., Rename..., Edit..., Move... and Delete... (section 11: tags are made only in Hex details and the Tags section; the user first said yes to the buttons, then chose ticks only). The ticks say which tags the icon carries; they apply on OK, and Cancel leaves the icon as it was. A short line says where new tags are made. The built-in palette note ("OK first makes an editable copy") stays.
- **Everywhere a thing gets a set of tags** uses that checklist: Link icon to tag, the swatch editor's and palette editor's tags (S7's shared "Add tag"), the New route style window's Tags (9.14), and any later window that gives a thing several tags. The developer builds it once, from Hex details' checklist, so they can't drift apart. Places that pick **one** tag (auto-tag rule conditions) and the Find filter keep their own pickers unless the user asks.
- Both are now standing rules for new UI (`claude/standing-rules.md` section 3, "Same pickers everywhere").

## 11. The Tag Tool is removed; tags are made and put on hexes by hand only in Hex details and the Tags section (2026-11-25)

**The user's words:** "remove 'tag' tool and the only place where you can manually enter a tag into the database or a swatch is through the tag section within hex details and the left side section... analyze what this will impact (including the erase tool)"

The director read "a swatch" as the hex (the user called a hex's name "the name of the swatch" earlier that day): new tags are made only in Hex details' Tags section and the left panel's Tags section, and tags go on hexes by hand only through Hex details. The director's impact analysis: the tool, its strip, its "New tag..." and its keys go; tagging becomes select-then-tick in Hex details (which already works on many hexes, in Paint and Annotate); the Stage 8 reason for keeping the Tag brush (brushing non-terrain tags such as "explored" or faction land across scattered hexes, Shift to remove) becomes select-then-tick; tags still reach hexes from swatches, icons, routes and rules; Erase's Ctrl combos removed tags; the other tag windows' New... buttons (approved in section 10) and the rules window's tag making conflict with the rule; seven tools free room at 1280 px.

**Q&A, the user's answers word for word** (the first round's answers were lost to other text, so the questions were asked again):
- *What can the other tag windows do?* "Tick existing tags only (Recommended) They use Hex details' tag checklist, but without New..., Child..., Rename..., Edit..., Move..., Delete.... This replaces your earlier yes to those buttons. The rules window can't make tags either. also, if a user wants to make a tag without it being impactful on the world (either no visual or mechanical feedback like elevation) it may be hard to keep track of warnig 'ask again?"" (quoted exactly, ending in the user's own double quote)
- *Should Erase still remove tags?* "erase shoiuld remove tags in the sense that it removes it only when 'everything' option is selected in erase tool, or if removing dependant tags, like swatch colors"
- *What happens to the tool keys?* "Move Move to 4"
- *Should Ctrl+drag with Select add every hex it passes over to the selection?* "Yes (Recommended)"
- *What do Erase's Ctrl and Shift+Ctrl do now?* "Nothing extra (Recommended)"
- *When should the warning about tags with no effect appear?* "When you make the tag (Recommended)"

**Decided:**
- **The Tag Tool goes**: its button in Paint's toolbar and Annotate's floating toolbar, its options row (the tag strip, the + with "New tag...", the Add tag / Remove tag switch), Shift+wheel over its strip, its commands (Shift+W, S, A, D; Southpaw Shift+O, L, K, ;) and their group in Edit > Shortcuts. Its settings (`brush_pins`, `brush_recent`) are no longer used; the developer drops them or leaves them and logs which. Picking a tag in the left Tags tree no longer picks a tool.
- **Tags are made by hand only** in Hex details' Tags section and the left Tags section (their New... and Child...). The auto-tag rules window can't make tags any more (it picks existing ones). The other tag windows (Link icon to tag, the swatch and palette editors, the icon editor, New route style) use Hex details' checklist **without** its six buttons: they tick existing tags only, with a short line saying where new tags are made (section 10 changed).
- **Tags go on hexes by hand only** through Hex details (one hex or every selected hex, in Paint and Annotate). Swatches, icons, routes and rules still bring their tags.
- **A warning for quiet tags:** when the user makes a tag (in Hex details or the Tags section) that nothing on the map shows or uses (no look: color, photo or icon; no Elevation, Obstructed View? or movement cost), a warning says it won't show on the map, that its hexes can be found with Find's tag filter, the hover window and Hex details, and offers to give it a look (the tag editor's Advanced section) or carry on. It has "Don't ask again" (`app.confirm`, S8-12; Help > Show Warnings Again brings it back). The developer settles the wording and exactly which properties count, and logs them.
- **Select: Ctrl+drag adds every hex it passes over to the selection**, so scattered hexes can be gathered and tagged at once in Hex details. The developer first checks what Ctrl+drag does with Select today (Ctrl+click toggles a hex, Ctrl+Shift+drag adds a box, S3), and logs any change. Southpaw needs no mirror.
- **Erase:** hand-added tags go only with "everything" (Ctrl+Shift+Alt); dependent tags go with their paint, icon or route; Ctrl and Shift+Ctrl do nothing extra; Ctrl+Alt is paint and icons (section 9's table, changed).
- **The tool keys** (Orthodox, Southpaw):

| Tool | Stage 9 | Stage 10 |
|---|---|---|
| Select | `1` (`0`) | `1` (`0`) |
| Swatches | `2` (`9`) | `2` (`9`) |
| Icons | `3` (`8`) | `3` (`8`) |
| Tag Stamp | `4` (`7`) | removed |
| Move | `Q` (`P`) | **`4` (`7`)** |
| Erase | `W` (`O`) | **`Q` (`P`)** |
| Routes | `E` (`I`) | **`W` (`O`)** |
| Portals | `R` (`U`) | **`E` (`I`)** |

  `R` (Southpaw `U`) is free. Keys the user set themselves stay; saved keys equal to Stage 9's defaults follow the new ones (as S9-4 did once). The toolbar order stays Select, Swatches, Icons, Move, Erase, Routes, Portals.
- **Seven tools** in the toolbar: the Swatches strip gets back the room it lost at 1280 px (S9-53).
- **Words:** "the Tag Tool", the tool name "Tags" and "the current tag" leave the app; the left panel's Tags section keeps its name, with nothing to clash with. Help > Controls, tooltips, hints, the README and the shortcut tables follow; the Tag brush's tests go.

## 12. Overlays unstashes into the left panel (2026-11-25)

**The user's words:** "when unstashing 'overlays selected on hex' it should stay within the left section, not pop out into its own window within the program."

**Decided:** unstashing a left-panel section always puts it back in its place in the left panel, never as a floating pop-out; it floats only when the user presses its pop-out button (S7-127). Overlays on selected hex is the case seen; the developer checks Find and Tag priority too (also stashed by default, 8.01), finds why Overlays pops out, and logs it.

## 13. Side panels never hide anything (2026-11-25)

**The user's words:** "making the left section bigger or smaller causes the items within that window to move around, basically all information and buttons should be accessable no matter how big or small the section is... if this requires a minimum, then so be it"

**Q&A:** *Should the right panel (Hex details) follow the same rule?* "Both side panels (Recommended)"

**Decided:**
- At any width the divider allows, **every piece of information and every button in both side panels stays reachable**: nothing cut off at the edge, hidden behind another control or pushed out of the panel. Text wraps; a row of buttons may wrap onto a second line, keeping its order.
- Each panel gets a **minimum width**, the narrowest at which that holds for every section (Find, View, Overlays, Layers, Scales, Grid, Icons, Tags, Tag priority, the docked hover window; Hex details' sections, including the tag checklist and its six buttons). The divider stops there, and the main window's own minimum grows if it must.
- A GUI test drags each divider to its minimum and checks that every widget of every section lies inside the panel's visible width.
- Pop-outs keep their own known issue (a floating pop-out shorter than its section cuts off, parked).

## 14. Shortcuts belong to their tool (2026-11-25)

**The user's words:** "as a general rule of thumb, most shortcuts only apply when a specific tool is selected, unless it would be condusive as a universal shortcut (like panning or mode switching), add this to the rules."

**Decided:** a standing rule (`claude/standing-rules.md` section 3, Keyboard): a new shortcut works only while its tool is active, in that tool's key scope (S7-45, `shortcuts.TOOL_OF`, listed under the tool in Edit > Shortcuts), unless it is useful everywhere: picking tools, modes, panning and zooming, view toggles, Levels and Scales, file and edit commands. Stage 10's developer checks the existing shortcuts against this and logs any that should move into a tool's scope, without changing them unless the brief says so.

## Answered before the brief (2026-11-25)

The Stage 10 brief, `claude/stage-10-prompt.md` (16 steps, 10.01 to 10.16), was written from sections 1 to 14 after these answers, word for word:
- *Checkpoints?* "No checkpoints (Recommended)"
- *Push to GitHub at the end?* "Yes, push at the end (Recommended)"
- *Starter tags on the built-in routes?* "No tags, like Stage 9's (Recommended)"
- *Should the route palette follow the swatch palette?* "No, pick each one (Recommended)"

Requests after the brief go in a new section here (if Stage 10 hasn't started) or in `claude/stage-11-future-list.md`.
