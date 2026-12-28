# The user's list for Stage 9

What the user has asked for since Stage 8 was handed back, word for word, with what each request means for the brief. It grows until the Stage 9 brief is written. Each item links to its detailed doc where there is one.

**The Stage 9 brief was written from sections 1 to 11 on 2026-11-23: `claude/stage-9-prompt.md`.** Later requests go in a new section below (or in `claude/stage-10-future-list.md` once Stage 9 has started).

## 1. Redesign the system icons (2026-11-22)

> all of these symbols circles in red are ugly, give me every single system icon so i can redesign it!

The user got `hexmap-system-icons-stage8.zip` and is redesigning the icons themselves. Every icon, its id and the code that draws it: `claude/system-icons.md`. Waiting for the redesigns.

## 2. A smoother look (2026-11-23)

> why is everything pixely and ugly

> note all changes to be made to make them smoother

Every change, in order, with the questions to ask first: `claude/smoothing-plan.md`.

## 3. The toolbar: Shift+wheel, one row, and "Tag Stamp" (2026-11-23)

> some other things to note, make it so that the shift+wheel works for the icon stamp and the tag brush feature...
>
> and move the palette to the middle (the same for icon stamp and tag brush)
>
> also rename 'Tag brush' to 'Tag Stamp'

**The screenshot** showed two pictures of Paint's toolbar with a red arrow from the top one to the bottom one:
- **Top (Stage 8 today):** row 1 is the mode switch, the tools, and Undo, Redo and Clear paint at the far right. Row 2 is the palette dropdown ("Political"), the strip (Air, Void, the swatches, the + hexagon), and Custom... with the current-color chip at the far right.
- **Bottom (wanted):** one row. The mode switch, the tools, a divider, then the palette dropdown, the strip and the + right after Erase; at the right, Custom... and the current-color chip, then Undo, Redo and Clear paint. The second row is gone.

**What it means:**

- **3a. Shift+wheel for the Icon Stamp and the Tag brush.** Today it is the Paintbrush's only (S7-44, S8-21): it steps through the palette strip and names the swatch.
  - Icon Stamp: Shift+wheel steps through the icons of the icon palette on show and picks each for stamping, named in the status bar (Annotate: its note).
  - Tag brush: Shift+wheel steps through its strip's chips (pinned, then recent) and makes each the brush tag, named the same way.
- **3b. One toolbar row.** The current tool's options (Stage 8's second row, S8-35) move into the top row, between the tools and Undo, for every tool that has options:
  - Paintbrush: palette dropdown, strip, +, then Custom... and the current-color chip at the right.
  - Icon Stamp: icon palette dropdown, strip, +, and the stamp's icon.
  - Tag brush: the tag strip with its +, and the Add tag / Remove tag choice.
  - The strip takes the room that's left and scrolls with its arrows when it doesn't fit. Check that the toolbar still fits at 1280 px wide (S4-24). This changes S8-35.
- **3c. Rename "Tag brush" to "Tag Stamp"** everywhere the user sees it: the tool button, tooltips, the Shortcuts window (its "Tag brush tool" group too), Help > Controls, tool hints, status messages and the README. Keep the internal ids (the tool id, the shortcut ids, the settings `brush_pins` and `brush_recent`) so saved keys and settings still match, as 8.07 did for the Paintbrush (S8-23). Its key is `4` (the Orthodox layout, 4a). Name only; it works as before.

**The user's answers (2026-11-23), word for word, then what they mean:**

> 1. just through its strip
> 2. refer to the pasted image as a crude example
> 3. no, although, allow a resizing option
> 4. what? elaborate

- **Tag Stamp's Shift+wheel** steps through its strip only (pinned, then recent tags).
- **Erase in the one row**, from the user's crude example (two pictures of Paint's toolbar with Erase on, a red arrow from today's to the wanted one): after Erase and a divider, the chips **Paint**, **Icons** and **Tags**, then one chip **"& everything else"** standing for Name and notes, Fields, Attachment, Keep and Block and Links (lit with Ctrl+Alt), a divider, then the keys line ("Shift: icons  Ctrl: tags  Shift+Ctrl: both  Alt: paint, tags and icons  Ctrl+Alt: everything"), then Undo, Redo and Clear paint at the right. The bold mode name ("Erase paint") is gone; the lit chips say it. Move's line ("Move 3 hexes: 1 will be overwritten") goes in the row the same way.
- **Annotate's floating toolbar** keeps its second line, but can be **resized**: a corner to drag, like the pop-outs' (S7-128), remembered. Wider shows more of its strip; narrower, the strip scrolls.
- **What to call "the brush tag"** once the tool is the Tag Stamp: **"the current tag"**, in every message ("Click or drag to add the current tag"). The user (2026-11-23): "for the whole stamp tag thing, yeah change the name in all the messages and keep this in mind for the future". "Brush" leaves the app's wording entirely (hints, tooltips, Help > Controls, status lines); internal ids may keep it.

## 4. Shortcuts, Path and Link tools, tooltips, terrain fields and swatches (2026-11-23)

The user's message, word for word (it began with the four answers above):

> also, make the pasted shortcuts the default shortcuts. this should be the orthodox position, pitch me a southpaw layout for this
>
> create a new tool called 'Path' that simply allows the creation of rivers or roads that can either go through or in between hexes... by default they should go in between, but the menu should have an option for the paths to go through... pitch me what the layout of the ui would look like... this should allow for the creation of rivers and roads... the shortcut for this shall be 'e'
>
> create a new tool called 'Link' that simply allows 2 hexes to be linked quickly... the shortcut for this shall be 'r'
>
> everything that does not currently have a hover information tidbit needs one
>
> when i hover over something at the edge of the screen, it goes off screen, fix it. (refer to screenshot)
>
> include Elevation and Obstructed View? as a standard field on each terrain & biome and muted terrain swatch... pitch me your idea for what each value should contain
>
> also remove lava as a swatch option... pitch me some other swatch options for terrain biomes and muted (as a general rule, everything you do for terrain & biomes, do it for muted terrain except the only change is the hex value of the swatch color)

### 4a. New default shortcuts: the "Orthodox" layout

The user's own Shortcuts window (five screenshots), which becomes the default. Keys not listed have none.

| Group | Command | Key |
|---|---|---|
| Tools | Select, Paintbrush, Icon Stamp, Tag Stamp | `1`, `2`, `3`, `4` |
| Tools | Move, Erase | `Q`, `W` |
| Tools (new, 4b and 4c) | Path, Link | `E`, `R` |
| Tag Stamp tool | Previous / next tag in the tree | `Shift+W` / `Shift+S` |
| Tag Stamp tool | Collapse or go to parent / expand or go to first child | `Shift+A` / `Shift+D` |
| View | Fit grid to window | `F` |
| View | Zoom in, Zoom out | none |
| View | Coordinate labels | `C` |
| View | Pan left, right, up, down | `Alt+A`, `Alt+D`, `Alt+W`, `Alt+S` |
| View | Hover window, Auto-expand canvas | none |
| Levels and Scales | Level down, Level up | `Z`, `X` |
| Levels and Scales | Show other Levels, Back up one Scale | `G`, `B` |
| Levels and Scales | Next smaller Scale at the selected hex | none |
| Modes | Paint, Annotate, Showcase | `F1`, `F2`, `F3` |
| Modes | Next mode, Previous mode | `Tab`, `Shift+Tab` |
| Find | Find hexes | `Ctrl+F` |
| File | New map, Open map | none |
| File | Save, Save as, Export image | `Ctrl+S`, `Ctrl+Shift+S`, `Ctrl+E` |
| Edit | Undo, Redo | `Ctrl+Z`, `Ctrl+Y` |
| Edit | Clear selection (leave Showcase) | `Esc` |
| Edit | Placeholder names, Auto-tag rules, Palettes, Icon palettes, Shortcuts | none |

- The "Also" column is empty: the old second keys are gone (`Home`, the arrow keys for panning, `Page Up` and `Page Down`, `+` and `-` and the keypad's, `Ctrl+N`, `Ctrl+T`, `Ctrl+O`, `Ctrl+R`, `Ctrl+Shift+Z`, and the tools' old letters `Q W S T V E` and numbers `5` and `6`). The wheel still zooms. This matches the user's saved `user_data/settings.json` of 2026-11-23.
- A user's own key changes are kept, as always (S5-1).
- **A Southpaw layout** (for the mouse in the left hand): **approved** ("southpaw mode is good, whenever making any shortcuts in the future, keep this mode in mind"). Every key goes to its mirror place on the right of the keyboard:

| Command | Orthodox | Southpaw |
|---|---|---|
| Select, Paintbrush, Icon Stamp, Tag Stamp | `1`, `2`, `3`, `4` | `0`, `9`, `8`, `7` |
| Move, Erase, Path, Link | `Q`, `W`, `E`, `R` | `P`, `O`, `I`, `U` |
| Tag Stamp: previous / next tag | `Shift+W` / `Shift+S` | `Shift+O` / `Shift+L` |
| Tag Stamp: collapse or parent / expand or first child | `Shift+A` / `Shift+D` | `Shift+K` / `Shift+;` |
| Pan left, right, up, down | `Alt+A`, `Alt+D`, `Alt+W`, `Alt+S` | `Alt+K`, `Alt+;`, `Alt+O`, `Alt+L` |
| Fit grid to window | `F` | `J` |
| Coordinate labels | `C` | `,` |
| Level down, Level up | `Z`, `X` | `/`, `.` |
| Show other Levels, Back up one Scale | `G`, `B` | `H`, `N` |
| Paint, Annotate, Showcase mode | `F1`, `F2`, `F3` | `F12`, `F11`, `F10` |
| Next mode, Previous mode | `Tab`, `Shift+Tab` | `\`, `Shift+\` |
| Ctrl shortcuts, `Esc`, and commands with no key | as Orthodox | as Orthodox |

  - **Choosing it:** Edit > Shortcuts... gets a **Layout: Orthodox / Southpaw** switch that swaps every default at once; keys the user set themselves stay as they set them.
  - **From now on, every new shortcut gets an Orthodox key and its Southpaw mirror** (also in `claude/standing-rules.md` section 3).

### 4b. A Path tool (`E`): rivers and roads

Draws rivers and roads that run **between hexes** (along their edges; the default) or **through hexes** (center to center), chosen in its options. **Approved as pitched on 2026-11-23** ("overall, the path tool is good"), with the user's additions:

- **The toolbar's one row** with Path picked: the style strip (River, Stream, Road, Trail, then the user's own, then a + hexagon), a divider, and a **Between hexes / Through hexes** switch (Between by default).
- **Drawing:** drag across the map; Between snaps corner to corner along the edges, Through snaps center to center. Going back over the last point takes it off. Letting go finishes the path, one undo step. A drag that starts on a path's end extends it; ending on another path joins them. **Shift+drag** takes off the parts it crosses. **Shift+wheel** steps through the styles. Right-click a path: rename, change style, delete.
- **Path styles** (the + at the end of the strip, or **Edit > Path Styles...**, a manager like Edit > Palettes). The **New path style** window (centered, a live preview over a few hexes, Cancel and OK) holds:
  - **Name**, **Color** (Choose...), **Width** (a share of a hex, so it scales with zoom),
  - **Line:** Solid, Dashed or Wavy; **Shape:** Gently curved or Straight,
  - **Border:** on or off, with its own color (the user's addition: "the border could be for contrast for a road, or no border for a river"),
  - **Placement:** Between hexes or Through hexes, the style's default (the toolbar switch can still change it),
  - **Tags** the path gives the hexes it touches (Add..., Remove).
  OK adds the style at the end of the strip and picks it (one undo step, "New path style"). Right-click a style: Edit style..., Rename..., Delete (asks when paths use it). Editing a style changes every path drawn with it. River, Stream, Road and Trail are built in and read-only; editing one offers an editable copy, as built-in palettes do. The user's styles are kept for every map, and maps carry copies of the ones they use, as palettes do (S3-2). Making and editing styles is Paint only; drawing paths works in Paint and Annotate.
- **Paths carry tags** (the user liked this idea): a Through path gives its tags to the hexes it crosses; a Between path to the hexes on both sides of its edges. Live, like color and icon tags (7.04, 8.10): rules, Find, the hover window and Hex details see them.
- **Per Level and Scale**, like paint; drawn over the fills and under icons and labels; shown in Annotate and Showcase and in exports.

### 4c. A Link tool (`R`): link two hexes quickly

Click one hex, then another: they are linked (S6-13, 7.18 and 7.19 hold the link model, the one-way links and the markers). Suggested details for the brief, unless the user says otherwise: a line follows the pointer after the first click; Esc cancels; the options row has Two-way / One-way and the marker; to link across Levels, change Level (`Z`, `X`) between the two clicks; it works in Paint and Annotate, as links do.

### 4d. Tooltips on everything

Every control without a tooltip gets one: buttons, checkboxes, dropdowns, number boxes, section headers, list columns, the strips' items and the dialogs' controls. Say what it does, and its key if it has one.

### 4e. Tooltips that stay on screen

The screenshot showed the Fields tooltip (E3423444) running off the right edge of the screen, from Hex details at the right of the window. Every tooltip (`Tooltip`, the strips' and the tag tree's) must stay inside the screen, or the monitor's work area on Windows (`ui/place.py` already finds it): flip to the pointer's other side, or slide in from the edge.

### 4f. Elevation and Obstructed View? on every terrain swatch

A standard Elevation and "Obstructed View?" for each swatch of Terrain & Biomes and Muted Terrain. **The values are approved** ("the values are good though"):

- **Elevation:** the height of the surface you stand or sail on, in whole levels: 0 sea level, 1 hills, 2 mountains, 3 high peaks; water is 0 (you look across its surface). It matches the starter tags' elevations (S7-100).
- **Obstructed View?:** Yes means a party standing in the hex sees only the six hexes around it, **and** the hex blocks sight past it: a full level of height against the cliff bonus, half a level on a sight line (section 10, the current meaning).

| Swatch | Elevation | Obstructed View? |
|---|---|---|
| deep water, shallow water, coral reef, beach, meadow, savanna, farmland, desert, tundra, mudflats, blighted land (grassland was here; removed in 6c) | 0 | No |
| forest, jungle, taiga, swamp | 0 | Yes |
| hills, badlands, glacier | 1 | No |
| mountain | 2 | **No** (changed in section 7) |
| high peaks | 3 | **No** (changed in section 7) |
| chasm | -1 | No |

- **Where they live** (pitched; part of the verdict still to come): fields on every hex painted with a terrain color, filled in from the swatch, which one hex can override (a clearing in a forest). Elevation still drives shading and rules.
- **Why:** the fog of war. The user: "if someone is within a forest, they should only be able to see the immediate hexes surrounding them (so the view is obstructed) but if the view is not obstructed (i.e. a massive region of grasslands), then they should be able to see 2 hexes around (or whatever other number the dm deems)". The director walked through how sight could work on 2026-11-23 (section 5); the user gives a verdict after.

### 4g. No lava; new terrain swatches

Remove the **lava** and **snow** swatches from Terrain & Biomes and Muted Terrain. Hexes already painted with them keep their color (S7-14).

**Approved new swatches** (Terrain & Biomes color, then Muted Terrain's):

| Swatch | Terrain | Muted |
|---|---|---|
| savanna | `#c9b85a` | `#cbb480` |
| taiga | `#2f5d52` | `#636d5c` |
| badlands | `#b8643f` | `#a37658` |
| glacier | `#a3d3e6` | `#c2cdc5` |
| high peaks | `#5d5664` | `#746a62` |
| farmland | `#d6cf6e` | `#d9c690` |
| coral reef | `#4cc2a8` | `#96baa3` |

- Rejected: scrubland, ash wastes, lake.
- Muted colors were worked out from how today's Terrain colors map to their Muted ones (a fit over the 14 pairs).
- Each new swatch needs a starter tag under "biome" (added to existing libraries by a one-time update, as 7.03 did), with its Elevation and Obstructed View?.
- **Open:** whether grassland stays next to savanna (the user: "if there's not enough difference between the two, just replace grassland with savanna"), and a second batch of candidates pitched on 2026-11-23 (section 5).

### 4h. A standing rule: Muted Terrain mirrors Terrain & Biomes

"everything you do for terrain & biomes, do it for muted terrain except the only change is the hex value of the swatch color". Same swatches, names, order, tags and fields; only the colors differ. Added to `claude/standing-rules.md` section 3.

## 5. Decisions on section 4, and the fog of war (2026-11-23)

The user's message, word for word:

> for the whole stamp tag thing, yeah change the name in all the messages and keep this in mind for the future
>
> southpaw mode is good, whenever making any shortcuts in the future, keep this mode in mind
>
> overall, the path tool is good, walk me through how someone would make a new path style, including the creation menu mockup... to the list of options (name, color, width, solid, dashed or wavy line, and Between or Through, gently curved or straight) add whether the line has a border or not (the border could be for contrast for a road, or no border for a river like the mockup you sent). I like the optional idea you gave
>
> before i fully give my answer in terms of elevation and view obstruction,,, i'm ultimately doing this for when we start working on the fog of war... for example, if someone is within a forest, they should only be able to see the immediate hexes surrounding them (so the view is obstructed) but if the view is not obstructed (i.e. a massive region of grasslands), then they should be able to see 2 hexes around (or whatever other number the dm deems). talk me through how this system could work and then i'll give a verdict.
>
> the values are good though
>
> all new swatches are approved except: scrubland, ash wastes and lake, (remove snow as a swatch) pitch me some more... what is the difference between savanna and grassland? if there's not enough difference between the two, just replace grassland with savanna.

What each part changed is recorded above (3, 4a, 4b, 4f, 4g).

**The fog of war, as walked through by the director (waiting for the user's verdict):**
- **Who sees:** a party marker the DM places and moves (one or more: scouts, a second party).
- **How far:** a sight range set by the DM for the map (2 to start). Standing in an Obstructed View? hex cuts it to 1: only the six around. Standing higher adds range (for example +1 per level above sea level, a DM setting), so the hills see 3.
- **What blocks:** a hex is seen when the straight line to it is clear. A hex on the way blocks it when it is higher than the viewer, or when it is Obstructed View? and not lower than the viewer. So the party sees into the first forest hex but not past it, and from the hills it sees over the trees. Where the line runs exactly between two hexes, it counts as clear if either side is.
- **Three states:** unexplored (black), explored but out of sight (dimmed, as last seen) and in sight (clear). Explored hexes are remembered in the map.
- **DM and players:** Paint and Annotate show the whole map with fog as a see-through layer; Showcase is the players' view, with fog solid. A brush to reveal or hide by hand, and Reset fog.
- **Later:** night or weather lowering the range, light sources, per-character sight.
- Built like the image layers' tiles (`ui/image_tiles.py`): a mask per tile, redrawn a hex at a time.

**The second batch of swatch candidates** (Terrain, Muted, Elevation, Obstructed View?): marsh `#5f8f7a` / `#8b947e` (0, No), mangrove `#3f7f62` / `#77866e` (0, Yes), moorland `#8a6f80` / `#928077` (1, No), dunes `#d99a4e` / `#c69f71` (0, Yes), salt flats `#efe6e0` / `#ecdec9` (0, No), canyon `#7a3e2a` / `#795741` (-1, No), dead forest `#7a705a` / `#8c7e67` (0, Yes). **All rejected** (section 6).

## 6. Path cleared, fog of war later, grassland out, descriptions and text boxes (2026-11-23)

The user's message, word for word:

> path tool is cleared to go, all looks good
>
> this is going to sound weird, but dont worry about actually implementing fog of war just yet. for now, we're just working on solidifying one of the foundations of it (we will be focusing on JUST elevation and obscured view for now) ... (the things we'll worry about later will be the party token, user roles (player vs dm), lighting, fog of war exceptions (beacons), internet connectivity, online hosting, character roles, players with multiple characters... blah blah blah).
>
> for elevation and obstructed view, i like the 3 examples you gave me... give me more cases of as many possible permutations of elevation and/or obstructed view. 'on grassland' example and 'in the forest' example both make sense to me. but something strikes me as off in the 'on the hills' example... need more info before verdict
>
> just remove grassland
>
> i dont like any of those new swatch ideas, pitch me 20 more, include all currently accepted swatches...
>
> also:
>
> about descriptions in all sections, make them minimizable... try to consolidate as much as possible
>
> any time an editable text box opens up, make it so you can actually edit it instead of having to manually click it. for example, when clicking ''+ field for this hex" you then have to manually click the text box... i dont like that.

**What it means:**
- **6a. The Path tool is cleared** as recorded in 4b.
- **6b. Fog of war is not built yet.** Stage 9 builds only its foundation: **Elevation and Obstructed View?** on the terrain swatches (4f). The sight rules matter now only for what the two values mean. The rest is parked (`claude/parked-tasks.md`, the Multiplayer update). The director showed 14 side-view cases on 2026-11-23 (open meadow, inside a forest, forest in the way and further out, hill in the way and further out, mountain behind a hill, on the hills, on the hills with a forest in the way, hills side by side, mountain in front of the hills, on a mountain as now and unmarked, on the water) and split "on the hills" into three separate choices:
  1. **Height adds range** (+1 per level), or range stays 2 and height only lets you see over things.
  2. **One level up clears the trees**, or **trees count as one level tall**, so only two levels up (a mountain) sees over a forest.
  3. **Heights only** (a taller thing behind a lower one stays hidden), or a **real sight line** (the peak shows above the hill).
  - **Recommended either way:** mark **mountain and high peaks Obstructed View? No**. Elevation already makes them block anyone lower; marked Yes, standing on a mountain counts as standing under cover (range 1). Obstructed View? then means "tall cover you stand under" (trees, jungle, swamp and the like).
  - The user's verdict goes here.
- **6c. Grassland is removed** from Terrain & Biomes and Muted Terrain (meadow stays). The accepted set is now: deep water, shallow water, coral reef, beach, meadow, savanna, farmland, forest, jungle, taiga, swamp, tundra, glacier, desert, badlands, hills, mountain, high peaks (18).
- **6d. Twenty more swatch ideas** were pitched on 2026-11-23, shown with the 18 accepted ones (Terrain, Muted, Elevation, Obstructed View?): open woodland `#9bbf62` / `#b9b885` (0, No), autumn forest `#d9822b` / `#bd8c5a` (0, Yes), bamboo grove `#6fd08c` / `#abc49c` (0, Yes), orchard `#7f9b3a` / `#9f9b67` (0, Yes), thicket `#4f4a2a` / `#6a5e44` (0, Yes), tall grass `#b5c44a` / `#c7bb7c` (0, Yes), alpine meadow `#c6e09a` / `#d8d4a9` (1, No), mesa `#d9a27a` / `#c9a786` (1, No), rocky crags `#7d8089` / `#928c80` (1, Yes), sea ice `#e4f1f7` / `#ebe6d7` (0, No), kelp forest `#2a6f73` / `#677b70` (0, Yes), mudflats `#7a6a55` / `#897962` (0, No), oasis `#2fb38a` / `#84ad90` (0, Yes), hot springs `#cfe3dc` / `#dcdac6` (0, Yes), ruins `#a39b8f` / `#aea18c` (0, Yes), blighted land `#7a5a6e` / `#836f68` (0, No), mushroom forest `#b06fc4` / `#a28595` (0, Yes), crystal fields `#b8a6e8` / `#baaeb7` (0, No), chasm `#2b2424` / `#4c4135` (-1, No), cherry grove `#e7a3c0` / `#ceaca5` (0, Yes). The user's picks go here.
- **6e. Descriptions fold away.** Every section's description text (for example Layers' "Each Level has its own hexes on the same grid...", the notes under lists, Icons' "Top first") can be folded away, and the fold is remembered. Consolidate them: one short line where possible, longer explanations moved into a tooltip (as E3423444 is on Fields). The developer lists each description it shortened or merged.
- **6f. New text boxes take the typing at once.** Whenever an editable text box appears (the name box after "+ Field for this hex", a new tag's or palette's name, Rename..., the % box of a Level, number boxes opened by a click, Find, every dialog's first box), it gets the keyboard focus with its text selected, so the user types straight away without clicking it.
- **6g. See section 7** for the verdicts on 6b and 6d.

## 7. Sight verdicts, the sight equations, and three more swatches (2026-11-23)

The user's message, word for word:

> 'Mountain behind a hill' mountain should be visible
> 'On a mountain, as the values are now' should be incorrect, 'On a mountain, if mountains weren't marked' should be correct. reevaluate then provide all cases with the necessary updates made.
>
> accepted swatches: chasm, mudflats, blighted land (give this land the 'hazardous' trait)... provide 20 more
>
> 1. higher elevation sees farther only when at a 'cliff' so if there is a 5x5x5 section of mountains and you are in the middle of it, you shouldn't see any farther than just normal vision on an open meadow... provide some of these in the sight cases
> 2. dont get caught up in the specifics of what is blocking the sight, the fact of the matter is that view IS obstructed. a hill should see over a forest, but because the view is obstructed, they gain no additional view benefits? what are the pros and cons
> 3. see above
> 4. OK!
> 5. see above
>
> give me the equations for how sight gets calculated, we'll evaluate

**Decided:**
- **Mountain and high peaks: Obstructed View? No** (answer 4). Obstructed View? means tall cover you stand under (trees, jungle, swamp and the like); height blocks through Elevation.
- **A taller thing behind a lower one shows** (a mountain behind a hill is visible).
- **Height adds range only at a "cliff"**: when you look down over land lower than you. In the middle of a mountain range you see as far as on an open meadow.
- **Accepted swatches: chasm, mudflats, blighted land.** Blighted land carries the starter tag **hazardous** as well as its own (as lava did). The accepted set is now 21: deep water, shallow water, coral reef, beach, meadow, savanna, farmland, forest, jungle, taiga, swamp, tundra, glacier, desert, badlands, hills, mountain, high peaks, chasm, mudflats, blighted land.

**The sight equations, as pitched (superseded by section 8; fog of war itself is parked):**
- `e(x)`: a hex's Elevation; `c(x)`: 1 if Obstructed View? is Yes, else 0; `h(x) = e(x) + c(x)`: the top of the hex (treetops count one level).
- `B`: the map's sight range, set by the DM (2 to start). `v`: the viewer's hex; `t`: the target hex; `n = d(v, t)` hexes apart; `m1 ... m(n-1)`: the hexes on the straight line between them.
- **Range:** `R = 1` when `c(v) = 1` (under cover). Otherwise `R = B + bonus`, where `bonus = e(v) - e(t)` when `e(t) < e(v)` and every `h(mi) < e(v)` (you look down, over nothing as high as you, treetops included), else `bonus = 0`.
- **Sight line:** `L(i) = e(v) + (h(t) - e(v)) * i / n`, the straight line from the viewer to the target's top.
- **Blocked** when some `mi` has `h(mi) > e(v)` and `h(mi) > L(i)`: higher than you and above the line.
- **Seen** when `n <= R` and nothing blocks. Neighbors (`n = 1`) are always seen. Where the line runs exactly between two hexes, it is checked on both sides and counts as clear if either side is.
- With these, a hill sees over a forest (the treetops are level with it, not higher) but gets no extra range across it (the treetops are not lower than it): the user's suggestion in answer 2, whose pros and cons were given on 2026-11-23.
- All cases were redrawn with these equations on 2026-11-23: open meadow, inside a forest, forest in the way, forest further out, hill in the way, hill further out, mountain behind a hill, mountain behind a forest, hill behind a hill, on the hills over open land, on the hills over a forest, in hill country, on a mountain at the range's edge, in the middle of a mountain range, one hex in from the range's edge, high peaks over a mountain range, down in a chasm, across a chasm, out on the water.

**Twenty more swatch ideas** (Terrain, Muted, Elevation, Obstructed View?; "hazardous" where marked): quicksand `#a88a4e` / `#aa926b` (0, No, hazardous), tar pits `#3a3026` / `#574b3a` (0, No, hazardous), sulfur flats `#e8e04a` / `#e8d287` (0, No, hazardous), acid pools `#b6e33a` / `#d4d180` (0, No, hazardous), webbed forest `#6b6b78` / `#837b72` (0, Yes, hazardous), haunted woods `#4a3f52` / `#635852` (0, Yes), petrified forest `#7f8a8a` / `#979384` (0, Yes), scorched land `#6e4030` / `#745944` (0, No), bone fields `#d9d2c0` / `#dbcdb5` (0, No), barrow downs `#6f7369` / `#88806e` (1, No), mist valley `#b9c0c6` / `#c5bfb1` (0, Yes), cliffs `#a0796a` / `#a08771` (2, No), floodplain `#8fb38a` / `#aeb192` (0, No), rice paddies `#9fd36a` / `#c2c78f` (0, No), fey glade `#7fe0b0` / `#b8d2b1` (0, No), wasteland `#9a8f7a` / `#a5977f` (0, No), abyssal deep `#1a2b55` / `#46484c` (0, No), storm sea `#4a5d73` / `#6e6f6a` (0, Yes), cavern `#4a4038` / `#645847` (0, No), solid rock `#57524c` / `#706656` (3, Yes). Picked: cavern and solid rock (section 8).

## 8. Cover only limits the viewer; cavern and solid rock; the Fields tooltip (2026-11-23)

The user's message, word for word (with a screenshot of the Fields tooltip, today's and the wanted one, with a red arrow between them):

> honestly for obstructed view, have the only change be that they can only see 1 hex around... so for forests 'On the hills, forest in front' should look the exact same as 'On the hills, open land below'... also make every example 6 units long and give back all the sight cases again. redo the equations
>
> accepted: caverns and solid rock... 20 more...
>
> also: update the fields hover information based on the pasted image

**8a. (Undone in section 9.) Obstructed View? only limits a party standing in it** to the six hexes around. Forests, swamps and the rest block no one else and cancel no one's cliff bonus. Only Elevation blocks the view.

**8b. The sight equations, redone** (superseded by section 9):
- `e(x)`: a hex's Elevation; `c(x)`: 1 if its Obstructed View? is Yes, else 0. `B`: the map's sight range, set by the DM (2 to start).
- `v`: the party's hex; `t`: the target hex, `n = d(v, t)` hexes away; `m1 ... m(n-1)`: the hexes on the straight line between them.
- **Range:** `R = 1` when `c(v) = 1`; otherwise `R = B + bonus`, where `bonus = e(v) - e(t)` when `e(t) < e(v)` and every `e(mi) < e(v)` (a cliff: looking down over land all lower than you), else `bonus = 0`.
- **Sight line:** `L(i) = e(v) + (e(t) - e(v)) * i / n`.
- **Blocked** when some `mi` has `e(mi) > e(v)` and `e(mi) > L(i)`: higher than you and above the line.
- **Seen** when `n <= R` and nothing blocks. Neighbors are always seen. A line running exactly between two hexes is checked on both sides and counts as clear if either side is.
- `c` appears only in the range: that is the user's rule.
- **Cases redrawn** (each six hexes long: the party and five ahead): open meadow, inside a forest, forest in the way, forest further out, a whole forest ahead, hill in the way, hill further out, mountain behind a hill, mountain behind a forest, hill behind a hill, on the hills over open land, on the hills with a forest in front (now the same as over open land), in hill country, on a mountain at the range's edge, in the middle of a mountain range, one hex in from the range's edge, high peaks over a mountain range, down in a chasm, across a chasm, out on the water, a cavern passage, solid rock in a cavern. Changed by 8a: forest in the way, a whole forest ahead, on the hills with a forest in front.

**8c. Accepted: cavern and solid rock** (for underground Levels). The accepted set is now 23: deep water, shallow water, coral reef, beach, meadow, savanna, farmland, mudflats, forest, jungle, taiga, swamp, tundra, glacier, desert, badlands, blighted land (hazardous), hills, mountain, high peaks, chasm, cavern, solid rock.

**Twenty more ideas** (Terrain, Muted, Elevation, Obstructed View?; "hazardous" where marked). Underground: subterranean lake `#234a5a` / `#565f59` (0, No), stalagmite forest `#7a6450` / `#87755e` (0, Yes), narrow tunnels `#5e5247` / `#746654` (0, Yes), old mine `#8a6d4e` / `#927c61` (0, No), glowworm grotto `#2f6b66` / `#687869` (0, No), rubble `#8f8270` / `#9c8d76` (1, No), ice cave `#9cc0cc` / `#b8beb3` (0, No), carved hall `#b3a58c` / `#b9a88f` (0, No), mineral pools `#3d8a78` / `#7a8f7b` (0, No, hazardous). Surface: scree slope `#9c9c94` / `#aba18f` (1, No), basalt plains `#3f4247` / `#60594e` (0, No), limestone karst `#d6d3c8` / `#daceb8` (0, No), rocky shore `#7d8b8f` / `#979486` (0, No), sea stacks `#55656c` / `#77756a` (1, No), slag heaps `#4d4a46` / `#696051` (1, No), quarry `#c4b8a0` / `#c8b89e` (-1, No), boulder field `#7f8670` / `#968f77` (0, Yes), hoodoos `#c98a5a` / `#b99470` (1, No), poison bog `#6f8a2a` / `#918d5a` (0, No, hazardous), steppe `#b8b27a` / `#c0b18b` (0, No). The user's picks go here.

**8d. The Fields tooltip (E3423444), updated:** a blank line goes **before** "Examples:" and none after it, and the tooltip fits inside its box and the screen (4e). Its text now, word for word:

```
A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, search and compare the same fact across hexes.

Examples:
* An "Explored" yes/no field on every biome hex lets a rule mark unexplored hexes so the party's progress shows on the map.
* A "Controlled by" pick-from-a-list field holding your factions lets Find show every hex the Cult of Kurtulmak holds.
```

## 9. Forests block like height; an Underground palette (2026-11-23)

The user's message, word for word:

> wait no, forests should block range in the same way as high elevation does. provide all sight cases and equations again
>
> pitch me a full underground palette...

**9a. Obstructed View? blocks like one more level of height**, and still limits a party standing in it to the six around. A forest hides what's behind it from a party on the ground, as a hill does; from the hills its treetops are level with you, so you see over them but get no cliff bonus across them (the same as hill country); from a mountain you see over it with the full bonus. This brings back the section 7 model and undoes 8a.

**9b. The sight equations** (superseded by section 10):
- `e(x)`: a hex's Elevation; `c(x)`: 1 if its Obstructed View? is Yes, else 0; `h(x) = e(x) + c(x)`: its top. `B`: the map's sight range, set by the DM (2 to start).
- `v`: the party's hex; `t`: the target hex, `n = d(v, t)` hexes away; `m1 ... m(n-1)`: the hexes on the straight line between them.
- **Range:** `R = 1` when `c(v) = 1`; otherwise `R = B + bonus`, where `bonus = e(v) - e(t)` when `e(t) < e(v)` and every `h(mi) < e(v)`, else `bonus = 0`.
- **Sight line:** `L(i) = e(v) + (h(t) - e(v)) * i / n`, from the party to the target's top.
- **Blocked** when some `mi` has `h(mi) > e(v)` and `h(mi) > L(i)`.
- **Seen** when `n <= R` and nothing blocks. Neighbors are always seen. A line running exactly between two hexes is checked on both sides and counts as clear if either side is.
- **Cases redrawn** (six hexes each): open meadow, inside a forest, forest in the way, forest further out, a whole forest ahead, hill behind a forest, forest behind a hill, hill in the way, hill further out, mountain behind a hill, mountain behind a forest, hill behind a hill, on the hills over open land, on the hills with a forest in front, in hill country, on a mountain at the range's edge, on a mountain with forest below, in the middle of a mountain range, one hex in from the range's edge, high peaks over a mountain range, down in a chasm, across a chasm, out on the water, a cavern passage, stalagmites in a cavern, solid rock in a cavern. Changed by 9a: forest in the way, a whole forest ahead, hill behind a forest, on the hills with a forest in front, stalagmites in a cavern.

**9c. An Underground palette, pitched** (a new built-in palette for cave and dungeon Levels; Elevation is relative to the Level's floor; "hazardous" where marked; the 20 surface and underground ideas of section 8 are replaced by this pitch):

| Swatch | Color | Elevation | Obstructed View? | Notes |
|---|---|---|---|---|
| cavern | `#4a4038` | 0 | No | open cave floor (accepted in 8c) |
| vast cavern | `#5c5046` | 0 | No | huge open chamber |
| narrow tunnels | `#3a322b` | 0 | Yes | tight, twisting passages |
| upper ledge | `#7a6a58` | 1 | No | a raised shelf: a cliff over the floor |
| rubble | `#8f8270` | 1 | No | collapsed rock |
| carved hall | `#b3a58c` | 0 | No | dressed stone, built rooms |
| old mine | `#8a6d4e` | 0 | No | timbered shafts |
| stalagmite forest | `#7a6450` | 0 | Yes | stone columns |
| fungal grove | `#8a5fa0` | 0 | Yes | giant mushrooms |
| crystal grotto | `#9b8fd6` | 0 | No | glittering walls |
| glowworm grotto | `#2f6b66` | 0 | No | faint blue light |
| ice cave | `#9cc0cc` | 0 | No | frozen walls |
| salt cavern | `#d8d2c4` | 0 | No | white crystal salt |
| subterranean lake | `#234a5a` | 0 | No | still, black water |
| flooded passage | `#3f6f7a` | 0 | No | waist-deep water |
| mineral pools | `#3d8a78` | 0 | No | caustic water; hazardous |
| foul air | `#8f9a5a` | 0 | Yes | poisonous gas; hazardous |
| webbed tunnels | `#8c8a94` | 0 | Yes | giant spiders; hazardous |
| chasm | `#2b2424` | -1 | No | a deep rift (also in Terrain & Biomes) |
| solid rock | `#57524c` | 3 | Yes | the cave wall (accepted in 8c) |

- Suggested with it: a starter tag "underground" with a child tag per swatch (as "biome" holds the terrain tags); cavern and solid rock move from Terrain & Biomes into Underground, chasm stays in both; underground rivers are drawn with the Path tool. Open: whether Underground gets a Muted twin, as Terrain & Biomes has.
- The user's picks and answers: section 10.

## 10. A hill shows behind a forest; Underground and Muted Underground; chasm in the overworld palettes; Select without colors (2026-11-23)

The user's message, word for word:

> 'Hill behind a forest' should not be 'partyseenhiddenoutoutout' it should be'partyseenseenoutoutout' instead... everything else is good. redo equations...
>
> the palette is mostly good. remove vast cavern, narrow tunnels, carved hall, glowworm grotto, subterranean lake. make sure to include a 'Muted Underground' palette as well
>
> include chasm in the 'overworld' palettes as well.
>
> also:
> when selecting the 'select' tool, do no have the palettes and colors be there

**10a. A hill right behind a forest shows.** "Hill behind a forest" (meadow, forest, hills, then meadow) becomes party, seen, seen, out, out, out. The other 25 cases of section 9 are approved as they were. So trees count as a **full level against the cliff bonus** (the user in section 9: "forests should block range in the same way as high elevation does"; on the hills you get no bonus across a forest) but only **half a level on a sight line**: they hide lower or level ground behind them, not a hill rising behind them.

**10b. The sight equations** (the current pitch; fog of war itself is parked):
- `e(x)`: a hex's Elevation; `c(x)`: 1 if its Obstructed View? is Yes, else 0. `B`: the map's sight range, set by the DM (2 to start).
- `h(x) = e(x) + c(x)`: a hex's height **for the range**. `s(x) = e(x) + c(x) / 2`: its height **on a sight line**.
- `v`: the party's hex; `t`: the target hex, `n = d(v, t)` hexes away; `m1 ... m(n-1)`: the hexes on the straight line between them.
- **Range:** `R = 1` when `c(v) = 1`; otherwise `R = B + bonus`, where `bonus = e(v) - e(t)` when `e(t) < e(v)` and every `h(mi) < e(v)`, else `bonus = 0`.
- **Sight line:** `L(i) = e(v) + (s(t) - e(v)) * i / n`, from the party to the target.
- **Blocked** when some `mi` has `s(mi) > e(v)` and `s(mi) > L(i)`.
- **Seen** when `n <= R` and nothing blocks. Neighbors are always seen. A line running exactly between two hexes is checked on both sides and counts as clear if either side is.
- **Checked** by running all 26 cases of section 9: the same results except "Hill behind a forest", which is now seen. With a longer range (`B = 3`), a hill right behind the trees shows, but a hill two hexes behind a forest next to the party stays hidden (the trees are close and cover more of the view).

**10c. The Underground palette and its Muted Underground twin.** Removed from the 9c pitch: vast cavern, narrow tunnels, carved hall, glowworm grotto, subterranean lake. The other 15 are kept, in this order. The Muted colors come from the same fit as Muted Terrain's (4g).

| Swatch | Underground | Muted Underground | Elevation | Obstructed View? | Notes |
|---|---|---|---|---|---|
| cavern | `#4a4038` | `#645847` | 0 | No | open cave floor |
| upper ledge | `#7a6a58` | `#897964` | 1 | No | a raised shelf: a cliff over the floor |
| rubble | `#8f8270` | `#9c8d76` | 1 | No | collapsed rock |
| old mine | `#8a6d4e` | `#927c61` | 0 | No | timbered shafts |
| stalagmite forest | `#7a6450` | `#87755e` | 0 | Yes | stone columns |
| fungal grove | `#8a5fa0` | `#8b767f` | 0 | Yes | giant mushrooms |
| crystal grotto | `#9b8fd6` | `#a59ba7` | 0 | No | glittering walls |
| ice cave | `#9cc0cc` | `#b8beb3` | 0 | No | frozen walls |
| salt cavern | `#d8d2c4` | `#dacdb6` | 0 | No | white crystal salt |
| flooded passage | `#3f6f7a` | `#717c73` | 0 | No | waist-deep water |
| mineral pools | `#3d8a78` | `#7a8f7b` | 0 | No | caustic water; hazardous |
| foul air | `#8f9a5a` | `#a59d75` | 0 | Yes | poisonous gas; hazardous |
| webbed tunnels | `#8c8a94` | `#9d9489` | 0 | Yes | giant spiders; hazardous |
| chasm | `#2b2424` | `#4c4135` | -1 | No | a deep rift (also in the overworld palettes, 10d) |
| solid rock | `#57524c` | `#706656` | 3 | Yes | the cave wall |

- Both are built-in palettes, listed after Muted Terrain. Elevation counts from the Level's floor.
- **Muted Underground mirrors Underground**, as Muted Terrain mirrors Terrain & Biomes: the same swatches, names, order, tags and fields; only the colors differ (the standing rule in `claude/standing-rules.md` section 3 now covers both pairs).
- Starter tags, as pitched in 9c (the user didn't object): a tag "underground" with a child tag per swatch, as "biome" holds the terrain tags, each with its Elevation and Obstructed View?; the three hazardous ones also carry "hazardous". Added to existing libraries by a one-time update, as 7.03 did.

**10d. Chasm is in the overworld palettes too.** The user calls Terrain & Biomes and Muted Terrain the **"overworld"** palettes. Chasm is in all four palettes, the same swatch with one starter tag (the developer picks where it sits in the tag tree and logs it). Read as: **cavern and solid rock move to Underground only**, as 9c suggested (the user named only chasm for both; ask if unsure). The overworld palettes now have 21 swatches: deep water, shallow water, coral reef, beach, meadow, savanna, farmland, mudflats, forest, jungle, taiga, swamp, tundra, glacier, desert, badlands, blighted land (hazardous), hills, mountain, high peaks, chasm.

**10e. No palette or colors with the Select tool.** Today Paint's toolbar shows the color row (palette dropdown, strip, +, Custom..., current-color chip) for every tool without a row of its own, Select included (`_sync_tool_options` in `hexmap/ui/app.py`). With Select picked, none of these show. Suggested: Select's one-line hint in their place, as Annotate's floating toolbar already shows ("Click a hex to select it. Double-click opens it in a window."). Every tool gets its own options row from now on (Path and Link have theirs, 4b and 4c), never the colors by default.

## 11. All sight cases again; hex borders in Annotate and Showcase (2026-11-23)

The user's message, word for word:

> give me all sight cases
>
> also:
>
> able to activate/deactivate hex borders in annotate/showcase mode

**11a. All 26 cases redrawn with the 10b equations** (six hexes each; trees drawn half a level tall, as on a sight line). The same results as section 9 except "Hill behind a forest", now party, seen, seen, out, out, out. The user's verdict goes here.

**11b. Hex borders in every mode.** Today the lines between hexes ("Gaps between hexes": View > Gaps Between Hexes and the View section's checkbox, S1-26) are Paint's only: Annotate and Showcase always hide them (S4-21; `_set_mode` and `_on_gaps` in `hexmap/ui/app.py`). From Stage 9 they can be turned on and off in Annotate and Showcase too. Pitched details, unless the user says otherwise:
- **Each mode remembers its own setting** (in `settings.json`): on in Paint, off in Annotate and Showcase to start, so the app looks as it does today until the user changes it.
- **A shortcut**, because Showcase has no menu bar: `V` (Orthodox), `M` (Southpaw), next to Coordinate labels' `C` and `,`. Listed in Edit > Shortcuts under View. In Showcase it shows a short note ("Hex borders on" / "off") that fades.
- In Annotate, View > Gaps Between Hexes and the checkbox work as in Paint, for Annotate's own setting.
- **The name:** the user calls them "hex borders"; suggested to rename "Gaps between hexes" to **"Hex borders"** wherever the user sees it (the menu, the checkbox, the Export dialog's "Lines between hexes" too), keeping the internal ids.
- Exports keep their own choice in the Export dialog, as today.
